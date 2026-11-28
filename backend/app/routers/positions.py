"""Routeur des postes de commandement et de responsabilité."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import Person, Position, Unit
from ..ranks import get_rank
from ..schemas import PersonOut, PositionAction, PositionCreate, PositionOut
from ..services import appoint_person, get_simulation, relieve_person

router = APIRouter(prefix="/positions", tags=["positions"])


def _holder(db: Session, position: Position) -> Person | None:
    return db.scalar(select(Person).where(Person.position_id == position.id,
                                          Person.status != "en_retraite"))


def _out(db: Session, position: Position) -> PositionOut:
    out = PositionOut.model_validate(position)
    unit = db.get(Unit, position.unit_id)
    out.unit_name = unit.name if unit else None
    holder = _holder(db, position)
    if holder is not None:
        person_out = PersonOut.model_validate(holder)
        person_out.unit_name = holder.unit.name if holder.unit else None
        person_out.position_title = position.title
        out.holder = person_out
    return out


@router.get("")
def list_positions(unit_id: int | None = None, vacant: bool | None = None,
                   db: Session = Depends(get_db)):
    query = select(Position).order_by(Position.unit_id, Position.title)
    if unit_id is not None:
        query = query.where(Position.unit_id == unit_id)
    result = []
    for position in db.scalars(query).all():
        holder = _holder(db, position)
        if vacant is True and holder is not None:
            continue
        if vacant is False and holder is None:
            continue
        result.append(_out(db, position).model_dump(mode="json"))
    return result


@router.post("", status_code=201)
def create_position(payload: PositionCreate, db: Session = Depends(get_db)):
    unit = db.get(Unit, payload.unit_id)
    if unit is None:
        raise HTTPException(404, "Unité introuvable.")
    exists = db.scalar(select(func.count(Position.id)).where(
        Position.unit_id == payload.unit_id, Position.title == payload.title))
    if exists:
        raise HTTPException(409, "Ce poste existe déjà dans cette unité.")
    position = Position(**payload.model_dump())
    db.add(position)
    today = get_simulation(db).current_date
    from ..services import add_journal
    add_journal(db, today, "organisation",
                f"Nouveau poste créé : {position.title} — {unit.name}.", unit_id=unit.id)
    db.commit()
    return _out(db, position)


@router.post("/{position_id}/appoint")
def appoint(position_id: int, payload: PositionAction,
            replace: bool = False, db: Session = Depends(get_db)):
    position = db.get(Position, position_id)
    if position is None:
        raise HTTPException(404, "Poste introuvable.")
    person = db.get(Person, payload.person_id)
    if person is None:
        raise HTTPException(404, "Militaire introuvable.")
    if person.status == "en_retraite":
        raise HTTPException(422, "Militaire en retraite.")
    today = get_simulation(db).current_date
    try:
        appoint_person(db, person, position, today, replace_holder=replace)
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc))
    return _out(db, position)


@router.post("/{position_id}/relieve")
def relieve(position_id: int, db: Session = Depends(get_db)):
    position = db.get(Position, position_id)
    if position is None:
        raise HTTPException(404, "Poste introuvable.")
    holder = _holder(db, position)
    if holder is None:
        raise HTTPException(422, "Ce poste est déjà vacant.")
    today = get_simulation(db).current_date
    relieve_person(db, holder, today, "Relevé de ses fonctions par décision administrative")
    db.commit()
    return _out(db, position)
