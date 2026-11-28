"""Connexion base de données et session SQLAlchemy.

SQLite par défaut (fichier local) ; il suffit de changer DATABASE_URL
pour migrer vers PostgreSQL sans toucher au reste du code.
"""

import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATA_DIR = Path(os.environ.get("SRHM_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
DEFAULT_SQLITE_PATH = DATA_DIR / "simulateur.db"
DATABASE_URL = os.environ.get("SRHM_DATABASE_URL", f"sqlite:///{DEFAULT_SQLITE_PATH}")

if DATABASE_URL.startswith("sqlite"):
    Path(DATABASE_URL.replace("sqlite:///", "")).parent.mkdir(parents=True, exist_ok=True)

engine_kwargs = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
