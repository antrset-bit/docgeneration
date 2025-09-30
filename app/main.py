import os
from pathlib import Path
from fastapi import FastAPI, Request, UploadFile, Form, File
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import select
from typing import List
import pandas as pd

from .database import init_db, get_session, ContractResponse, TemplateMap, GeneratedDoc, ReportRow
from .utils.storage import ensure_tree, song_folder, FORMS, REPORTS, CONTRACTS
from .utils.docgen import generate_contract_from_template
from .utils.reports import combine_zvonko_excels
from .utils.emailer import send_mail

app = FastAPI()
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

ensure_tree()
init_db()

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "title": "Опросник"})

@app.post("/submit")
async def submit(
    request: Request,
    contract_number: str = Form(None),
    contract_date: str = Form(None),
    period_license: str = Form(None),
    per_income: float = Form(None),
    copyright: str = Form(None),
    usage_methods: str = Form(None),
    objects: str = Form(None),
    track_title: str = Form(...),
    isrc: str = Form(None),
    album: str = Form(None),
    release_year: str = Form(None),
    holders_count: int = Form(None),
    email1: str = Form(...),
    author_folder: str = Form(...),
    track_file: UploadFile = File(None),
    cover_image: UploadFile = File(None),
):
    folder = song_folder(track_title, author_folder)
    track_path = None; cover_path = None
    if track_file:
        track_path = folder / f"track_{track_file.filename}"
        with open(track_path, "wb") as f: f.write(await track_file.read())
    if cover_image:
        cover_path = folder / f"cover_{cover_image.filename}"
        with open(cover_path, "wb") as f: f.write(await cover_image.read())

    with get_session() as s:
        r = ContractResponse(
            contract_number=contract_number,
            contract_date=contract_date,
            period_license=period_license,
            per_income=per_income,
            copyright=copyright,
            usage_methods=usage_methods,
            objects=objects,
            track_title=track_title,
            isrc=isrc,
            album=album,
            release_year=release_year,
            holders_count=holders_count,
            email1=email1,
            track_file=str(track_path) if track_path else None,
            cover_image=str(cover_path) if cover_path else None,
            extras={},
        )
        s.add(r); s.commit()
    return RedirectResponse(url="/contracts", status_code=303)

@app.get("/contracts", response_class=HTMLResponse)
async def contracts(request: Request):
    with get_session() as s:
        rows = s.exec(select(ContractResponse).order_by(ContractResponse.id.desc())).all()
    return templates.TemplateResponse("contracts.html", {"request": request, "rows": rows, "title": "Договоры"})

@app.post("/templates/add")
async def add_template(key1: str = Form(...), key2: str = Form(...), tpl: UploadFile = File(...)):
    path = FORMS / tpl.filename
    with open(path, "wb") as f: f.write(await tpl.read())
    with get_session() as s:
        s.add(TemplateMap(key1=key1, key2=key2, template_path=str(path)))
        s.commit()
    return RedirectResponse(url="/contracts", status_code=303)

@app.post("/contracts/get-contract")
async def get_contract(sel: List[int] = Form(default=[])):
    if not sel: return RedirectResponse(url="/contracts", status_code=303)
    with get_session() as s:
        for rid in sel:
            r = s.get(ContractResponse, rid)
            if not r: continue
            t = s.exec(select(TemplateMap).where(TemplateMap.key1 == str(r.holders_count or '')).where(TemplateMap.key2 == (r.album or ''))).first()
            if not t: t = s.exec(select(TemplateMap)).first()
            if not t: continue
            context = {
                "contract_number": r.contract_number or "",
                "contract_date": r.contract_date or "",
                "period_license": r.period_license or "",
                "per_income": r.per_income or "",
                "copyright": r.copyright or "",
                "usage_methods": r.usage_methods or "",
                "objects": r.objects or "",
                "music_name": r.track_title or "",
                "albom": r.album or "",
                "date_release": r.release_year or "",
                "isrc": r.isrc or "",
                "email": r.email1 or "",
                "holders_count": r.holders_count or "",
            }
            name_mask = "Contract_{cl_contract_number}_{cl_contract_date}_{cl_music_name}.docx"
            out_dir = song_folder(r.track_title or "Unknown", r.name1 or "Author")
            path = generate_contract_from_template(Path(t.template_path), context, out_dir, name_mask)
            s.add(GeneratedDoc(response_id=r.id, file_path=str(path), web_name=Path(path).name))
        s.commit()
    return RedirectResponse(url="/contracts", status_code=303)

@app.get("/contracts/send/{rid}")
async def send_contract(rid: int):
    with get_session() as s:
        r = s.get(ContractResponse, rid)
        if not r or not r.email1: return RedirectResponse(url="/contracts", status_code=303)
        g = s.exec(select(GeneratedDoc).where(GeneratedDoc.response_id == r.id).order_by(GeneratedDoc.id.desc())).first()
        if not g: return RedirectResponse(url="/contracts", status_code=303)
        data = Path(g.file_path).read_bytes()
    import asyncio
    try:
        asyncio.create_task(send_mail(r.email1, "Draft Contract", f"<p>Ваш драфт: {g.web_name}</p>", attachments=[{"data": data, "filename": g.web_name, "mimetype": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}]))
    except RuntimeError:
        asyncio.run(send_mail(r.email1, "Draft Contract", f"<p>Ваш драфт: {g.web_name}</p>", attachments=[{"data": data, "filename": g.web_name, "mimetype": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}]))
    return RedirectResponse(url="/contracts", status_code=303)

@app.get("/reports", response_class=HTMLResponse)
async def reports_page(request: Request):
    with get_session() as s:
        quarters = [q[0] for q in s.exec(select(ReportRow.quarter).distinct()).all() if q[0]]
    return templates.TemplateResponse("reports.html", {"request": request, "quarters": quarters, "title":"Отчеты"})

@app.post("/reports/upload", response_class=HTMLResponse)
async def reports_upload(request: Request, files: List[UploadFile] = File(...)):
    paths = []
    for f in files:
        p = REPORTS / f.filename
        with open(p, "wb") as out: out.write(await f.read())
        paths.append(p)
    df = combine_zvonko_excels(paths)
    temp = REPORTS / "temp_summary.csv"
    df.to_csv(temp, index=False)
    with get_session() as s:
        quarters = [q[0] for q in s.exec(select(ReportRow.quarter).distinct()).all() if q[0]]
    summary = df.to_dict("records")
    return templates.TemplateResponse("reports.html", {"request": request, "summary": summary, "quarters": quarters})

@app.post("/reports/save")
async def reports_save(quarter: str = Form(...)):
    temp = REPORTS / "temp_summary.csv"
    if not temp.exists(): return RedirectResponse(url="/reports", status_code=303)
    df = pd.read_csv(temp)
    with get_session() as s:
        for _, row in df.iterrows():
            title, isrc, amount = row["track_title"], row["isrc"], float(row["amount"])
            c = s.exec(select(ContractResponse).where(ContractResponse.track_title == title)).first()
            contract_number = c.contract_number if c else None
            s.add(ReportRow(track_title=title, isrc=isrc, amount=amount, quarter=quarter, contract_number=contract_number))
        s.commit()
    return RedirectResponse(url=f"/reports/view/{quarter}", status_code=303)

@app.get("/reports/view/{quarter}", response_class=HTMLResponse)
async def reports_view(request: Request, quarter: str):
    with get_session() as s:
        rows = s.exec(select(ReportRow).where(ReportRow.quarter == quarter)).all()
    summary = []
    for r in rows:
        payout = r.amount - 0.0
        summary.append({"track_title": r.track_title, "isrc": r.isrc, "amount": r.amount, "quarter": r.quarter, "contract_number": r.contract_number, "payout": payout if r.amount > 5000 else 0.0})
    return templates.TemplateResponse("reports.html", {"request": request, "summary": summary, "quarters": [quarter], "title":"Отчеты"})

@app.post("/reports/send")
async def reports_send():
    with get_session() as s:
        emails = [r.email1 for r in s.exec(select(ContractResponse.email1).distinct()).all() if r[0]]
    csv_path = REPORTS / "temp_summary.csv"
    if not csv_path.exists(): return RedirectResponse(url="/reports", status_code=303)
    data = Path(csv_path).read_bytes()
    import asyncio
    try:
        asyncio.run(send_mail(emails, "Отчет", "<p>Сводный отчет во вложении</p>", attachments=[{"data": data, "filename":"report.csv", "mimetype":"text/csv"}]))
    except Exception: pass
    return RedirectResponse(url="/reports", status_code=303)

@app.get("/generated", response_class=HTMLResponse)
async def generated(request: Request):
    files = [{"name": p.name, "path": str(p)} for p in CONTRACTS.rglob("*.docx")]
    return templates.TemplateResponse("generated.html", {"request": request, "files": files, "title":"Сформированные отчеты"})

@app.get("/download")
async def download(path: str):
    p = Path(path)
    if not p.exists(): return HTMLResponse("Not found", status_code=404)
    return FileResponse(path, filename=p.name)
