from pathlib import Path
from docxtpl import DocxTemplate
from datetime import datetime

def generate_contract_from_template(template_path: Path, context: dict, out_dir: Path, name_mask: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = DocxTemplate(str(template_path))
    ctx = {}
    for k, v in context.items():
        ctx[k] = v
        if not k.startswith('cl_'):
            ctx[f'cl_{k}'] = v
    doc.render(ctx)
    safe = lambda s: ''.join(c if c.isalnum() or c in ' ._-' else '_' for c in str(s))
    try:
        out_name = name_mask.format(**{k: safe(v) for k, v in ctx.items()})
    except Exception:
        out_name = f"Contract_{datetime.now():%Y%m%d_%H%M%S}.docx"
    out_path = out_dir / out_name
    doc.save(str(out_path))
    return out_path
