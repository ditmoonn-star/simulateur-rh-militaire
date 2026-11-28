"""Sauvegarde, exportation, importation et restauration des données.

- Export CSV du personnel (filtres compatibles).
- Export JSON complet de la base.
- Points de sauvegarde horodatés (fichiers JSON) avec restauration.
- Importation d'un export JSON.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime
from sqlalchemy import Date, DateTime, JSON
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import (Base, CareerEvent, EffectifSnapshot, Evaluation,
                      JournalEntry, MutationRequest, Person, Position,
                      PromotionRequest, Settings, SimulationState,
                      TrainingDef, TrainingEnrollment, Unit)
from ..ranks import get_rank
from ..services import add_journal, get_simulation

router = APIRouter(prefix="/backup", tags=["backup"])

BACKUP_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "backups"

# Ordre d'insertion respectant les clés étrangères
TABLE_ORDER = [
    Settings, SimulationState, Unit, Position, Person, CareerEvent,
    Evaluation, TrainingDef, TrainingEnrollment, PromotionRequest,
    MutationRequest, JournalEntry, EffectifSnapshot,
]

JSON_FIELDS = {"extra", "data", "min_grade_seniority", "quotas_per_year"}


def _coerce(model, row: dict) -> dict:
    """Reconstruit les types Python (dates, JSON) depuis une ligne sérialisée."""
    clean = {}
    columns = {c.name: c for c in model.__table__.columns}
    for key, value in row.items():
        if key not in columns:
            continue
        column = columns[key]
        if isinstance(column.type, DateTime) and isinstance(value, str):
            try:
                value = datetime.fromisoformat(value)
            except ValueError:
                pass
        elif isinstance(column.type, Date) and isinstance(value, str):
            try:
                value = date.fromisoformat(value)
            except ValueError:
                pass
        elif isinstance(column.type, JSON) and isinstance(value, str):
            try:
                value = json.loads(value)
            except Exception:
                pass
        clean[key] = value
    return clean


def _row_to_dict(obj) -> dict:
    result = {}
    for column in obj.__table__.columns:
        value = getattr(obj, column.name)
        if isinstance(value, (date, datetime)):
            value = value.isoformat()
        result[column.name] = value
    return result


def _serialize_all(db: Session) -> dict:
    payload = {"exported_at": datetime.now().isoformat(), "tables": {}}
    for model in TABLE_ORDER:
        rows = db.scalars(select(model)).all()
        payload["tables"][model.__tablename__] = [_row_to_dict(r) for r in rows]
    return payload


@router.get("/personnel.csv")
def export_personnel_csv(db: Session = Depends(get_db)):
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Matricule", "Nom", "Prénom", "Date naissance", "Incorporation",
                     "Armée", "Spécialité", "Statut", "Grade", "Date grade",
                     "Unité", "Fonction"])
    people = db.scalars(select(Person)).all()
    units = {u.id: u.name for u in db.scalars(select(Unit)).all()}
    positions = {p.id: p.title for p in db.scalars(select(Position)).all()}
    for person in people:
        writer.writerow([
            person.matricule, person.last_name, person.first_name,
            person.birth_date.isoformat(), person.incorporation_date.isoformat(),
            person.branch, person.specialty, person.status,
            get_rank(person.rank_code).label(person.branch),
            person.rank_date.isoformat(),
            units.get(person.unit_id, ""), positions.get(person.position_id, ""),
        ])
    output.seek(0)
    return StreamingResponse(
        iter(["\ufeff" + output.read()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=personnel.csv"})


@router.get("/all.json")
def export_all_json(db: Session = Depends(get_db)):
    return _serialize_all(db)


@router.post("/import.json")
async def import_all_json(file: UploadFile, db: Session = Depends(get_db)):
    try:
        raw = json.loads((await file.read()).decode("utf-8"))
        tables = raw["tables"]
    except Exception:
        raise HTTPException(422, "Fichier JSON invalide ou incompatible.")
    for model in reversed(TABLE_ORDER):
        db.query(model).delete()
    for model in TABLE_ORDER:
        for row in tables.get(model.__tablename__, []):
            db.add(model(**_coerce(model, row)))
    db.commit()
    add_journal(db, get_simulation(db).current_date, "système",
                "Importation de données effectuée (restauration d'un export JSON).")
    db.commit()
    return {"imported": True}


@router.post("/create")
def create_backup(db: Session = Depends(get_db)):
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    payload = _serialize_all(db)
    (BACKUP_DIR / name).write_text(json.dumps(payload, ensure_ascii=False),
                                   encoding="utf-8")
    add_journal(db, get_simulation(db).current_date, "système",
                f"Point de sauvegarde créé : {name}.")
    db.commit()
    return {"created": name}


@router.get("/list")
def list_backups():
    if not BACKUP_DIR.exists():
        return []
    return sorted([f.name for f in BACKUP_DIR.glob("backup_*.json")], reverse=True)


@router.post("/restore/{name}")
def restore_backup(name: str, db: Session = Depends(get_db)):
    path = BACKUP_DIR / Path(name).name
    if not path.exists():
        raise HTTPException(404, "Sauvegarde introuvable.")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        tables = payload["tables"]
    except Exception:
        raise HTTPException(422, "Sauvegarde illisible.")
    for model in reversed(TABLE_ORDER):
        db.query(model).delete()
    for model in TABLE_ORDER:
        for row in tables.get(model.__tablename__, []):
            db.add(model(**_coerce(model, row)))
    db.commit()
    return {"restored": name}
