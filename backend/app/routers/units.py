"""Routeur des unités : organigramme, effectifs, historique administratif."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import JournalEntry, Person, Position, Unit
from ..ranks import get_rank
from ..schemas import UnitCreate, UnitOut, UnitUpdate
from ..services import add_journal, check_unit_parent_no_cycle, get_simulation, \
    unit_strength, unit_strength_recursive

router = APIRouter(prefix="/units", tags=["units"])


def _unit_out(db: Session, unit: Unit) -> dict:
    out = UnitOut.model_validate(unit)
    commander = None
    if unit.commander_id:
        person = db.get(Person, unit.commander_id)
        if person:
            commander = {"id": person.id, "name": f"{person.first_name} {person.last_name}",
                         "rank": get_rank(person.rank_code).label(person.branch)}
    return {**out.model_dump(), "commander": commander}


@router.get("/tree")
def unit_tree(db: Session = Depends(get_db)):
    units = db.scalars(select(Unit).options(joinedload(Unit.parent))).all()
    persons = db.scalars(select(Person).where(Person.status != "en_retraite")).all()
    count_by_unit: dict[int, int] = {}
    for person in persons:
        if person.unit_id:
            count_by_unit[person.unit_id] = count_by_unit.get(person.unit_id, 0) + 1

    def build(unit: Unit) -> dict:
        return {
            "id": unit.id,
            "name": unit.name,
            "unit_type": unit.unit_type,
            "parent_id": unit.parent_id,
            "garrison": unit.garrison,
            "theoretical_strength": unit.theoretical_strength,
            "real_strength": count_by_unit.get(unit.id, 0),
            "commander": None,
            "children": [build(child) for child in
                         sorted(unit.children, key=lambda u: u.name)],
        }

    roots = [u for u in units if u.parent_id is None]
    return [build(root) for root in roots]


@router.get("")
def list_units(db: Session = Depends(get_db)):
    units = db.scalars(select(Unit).order_by(Unit.name)).all()
    result = []
    for unit in units:
        out = _unit_out(db, unit)
        out["real_strength"] = unit_strength(db, unit.id)
        out["real_strength_recursive"] = unit_strength_recursive(db, unit)
        result.append(out)
    return result


@router.post("", status_code=201)
def create_unit(payload: UnitCreate, db: Session = Depends(get_db)):
    if payload.parent_id is not None and db.get(Unit, payload.parent_id) is None:
        raise HTTPException(404, "Unité mère introuvable.")
    unit = Unit(**payload.model_dump())
    db.add(unit)
    today = get_simulation(db).current_date
    db.flush()
    add_journal(db, today, "organisation",
                f"Nouvelle unité créée : {unit.name} ({unit.unit_type}).",
                unit_id=unit.id)
    db.commit()
    return _unit_out(db, unit)


@router.get("/{unit_id}")
def get_unit(unit_id: int, db: Session = Depends(get_db)):
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise HTTPException(404, "Unité introuvable.")
    members = db.scalars(select(Person).options(joinedload(Person.position))
                         .where(Person.unit_id == unit_id,
                                Person.status != "en_retraite")).all()
    positions = db.scalars(select(Position).where(Position.unit_id == unit_id)).all()
    journal = db.scalars(select(JournalEntry).where(JournalEntry.unit_id == unit_id)
                         .order_by(JournalEntry.entry_date.desc()).limit(50)).all()
    return {
        **_unit_out(db, unit),
        "real_strength": unit_strength(db, unit.id),
        "real_strength_recursive": unit_strength_recursive(db, unit),
        "members": [{
            "id": p.id, "matricule": p.matricule,
            "name": f"{p.last_name} {p.first_name}",
            "rank": get_rank(p.rank_code).label(p.branch),
            "position": p.position.title if p.position else None,
            "status": p.status,
        } for p in sorted(members, key=lambda x: x.last_name)],
        "positions": [{
            "id": pos.id, "title": pos.title, "min_rank_level": pos.min_rank_level,
            "is_command": pos.is_command,
            "holder_id": holder.id if (holder := db.scalar(select(Person).where(
                Person.position_id == pos.id, Person.status != "en_retraite"))) else None,
        } for pos in positions],
        "journal": [{"entry_date": str(j.entry_date), "category": j.category,
                     "message": j.message} for j in journal],
    }


@router.put("/{unit_id}")
def update_unit(unit_id: int, payload: UnitUpdate, db: Session = Depends(get_db)):
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise HTTPException(404, "Unité introuvable.")
    data = payload.model_dump(exclude_unset=True)
    if "parent_id" in data:
        try:
            check_unit_parent_no_cycle(db, unit, data["parent_id"])
        except ValueError as exc:
            raise HTTPException(422, str(exc))
    for field, value in data.items():
        setattr(unit, field, value)
    today = get_simulation(db).current_date
    add_journal(db, today, "organisation", f"Unité mise à jour : {unit.name}.",
                unit_id=unit.id)
    db.commit()
    return _unit_out(db, unit)


@router.delete("/{unit_id}")
def delete_unit(unit_id: int, db: Session = Depends(get_db)):
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise HTTPException(404, "Unité introuvable.")
    if unit.children:
        raise HTTPException(422, "Impossible de supprimer une unité ayant des subordonnées.")
    occupied = db.scalar(select(Person.id).where(Person.unit_id == unit_id).limit(1))
    if occupied:
        raise HTTPException(422, "Impossible de supprimer une unité occupée.")
    db.delete(unit)
    db.commit()
    return {"deleted": unit_id}
