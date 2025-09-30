from sqlmodel import SQLModel, Field, create_engine, Session
from typing import Optional, Dict
from sqlalchemy import Column, JSON
import os

# Use absolute path so sqlite can open it inside container and on Render (mounted disk at /data)
DB_URL = os.environ.get("DATABASE_URL", "sqlite:////data/contract_service.db")
connect_args = {"check_same_thread": False} if DB_URL.startswith("sqlite") else {}
engine = create_engine(DB_URL, echo=False, connect_args=connect_args)

class ContractResponse(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    is_selected: bool = False
    contract_number: Optional[str] = None
    contract_date: Optional[str] = None
    period_license: Optional[str] = None
    per_income: Optional[float] = None
    copyright: Optional[str] = None
    usage_methods: Optional[str] = None
    objects: Optional[str] = None
    track_file: Optional[str] = None
    album: Optional[str] = None
    release_year: Optional[str] = None
    cover_image: Optional[str] = None
    authors_words: Optional[str] = None
    authors_music: Optional[str] = None
    performers: Optional[str] = None
    phonogram_maker: Optional[str] = None
    cover_right_holder: Optional[str] = None
    holders_count: Optional[int] = None
    citizenship1: Optional[str] = None
    name1: Optional[str] = None
    tax_status1: Optional[str] = None
    share1: Optional[float] = None
    requisites1: Optional[str] = None
    email1: Optional[str] = None
    phone1: Optional[str] = None
    quarter: Optional[str] = None
    track_title: Optional[str] = None
    isrc: Optional[str] = None
    extras: Dict = Field(default_factory=dict, sa_column=Column(JSON))

class TemplateMap(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    key1: str
    key2: str
    template_path: str

class GeneratedDoc(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    response_id: int
    file_path: str
    web_name: str

class ReportRow(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    track_title: str
    isrc: str
    amount: float
    platform: Optional[str] = None
    quarter: Optional[str] = None
    contract_number: Optional[str] = None

def init_db():
    os.makedirs('/data', exist_ok=True)  # ensure /data exists
    SQLModel.metadata.create_all(engine)

def get_session():
    return Session(engine)
