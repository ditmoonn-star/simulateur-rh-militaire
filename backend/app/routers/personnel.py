"""Routeur du personnel : dossiers individuels, recherche, évaluations, transferts."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import CareerEvent, Evaluation, Person, Position, TrainingEnrollment, Unit
from ..ranks import RANKS_BY_CODE, get_rank
from ..schemas import (EvaluationIn, EvaluationOut, PersonCreate, PersonDetail,
                       PersonOut, PersonUpdate)
from ..services import (add_event, add_journal, get_simulation,
                        superior_of, transfer_person)

router = APIRouter(prefix="/personnel", tags=["personnel"])


def _person_out(db: Session, person: Person) -> PersonOut:
    out = PersonOut.model_validate(person)
    out.unit_name = person.unit.name if person.unit else None
    out.position_title = person.position.title if person.position else None
    return out


def _check_matricule_unique(db: Session, matricule: str, exclude_id: int | None = None):
    query = select(func.count(Person.id)).where(Person.matricule == matricule)
    if exclude_id:
        query = query.where(Person.id != exclude_id)
    if db.scalar(query):
        raise HTTPException(409, f"Le matricule {matricule} existe déjà.")


@router.get("", response_model=list[PersonOut])
def list_personnel(
    db: Session = Depends(get_db),
    q: str | None = None,
    rank_code: str | None = None,
    category: str | None = None,
    unit_id: int | None = None,
    status: str | None = None,
    branch: str | None = None,
    specialty: str | None = None,
    min_service_years: float | None = Query(default=None, ge=0),
    limit: int = Query(default=200, le=2000),
    offset: int = 0,
):
    query = select(Person).options(joinedload(Person.unit), joinedload(Person.position))
    if q:
        like = f"%{q.strip().lower()}%"
        query = query.where(or_(
            func.lower(Person.last_name).like(like),
            func.lower(Person.first_name).like(like),
            func.lower(Person.matricule).like(like),
        ))
    if rank_code:
        query = query.where(Person.rank_code == rank_code)
    if category:
        codes = [code for code, rank in RANKS_BY_CODE.items() if rank.category == category]
        query = query.where(Person.rank_code.in_(codes))
    if unit_id is not None:
        query = query.where(Person.unit_id == unit_id)
    if status:
        query = query.where(Person.status == status)
    if branch:
        query = query.where(Person.branch == branch)
    if specialty:
        query = query.where(Person.specialty == specialty)
    if min_service_years is not None:
        query = query.where(
            Person.incorporation_date <= date.today()  # placeholder remplacé ci-dessous
        )
    query = query.order_by(Person.last_name, Person.first_name).limit(limit).offset(offset)
    people = db.scalars(query).unique().all()
    result = [_person_out(db, p) for p in people]
    if min_service_years is not None:
        sim_date = get_simulation(db).current_date
        result = [p for p in result
                  if (sim_date - p.incorporation_date).days / 365.25 >= min_service_years]
    return result


@router.post("", response_model=PersonOut, status_code=201)
def create_person(payload: PersonCreate, db: Session = Depends(get_db)):
    from ..seed import _matricule  # générateur de matricule fictif unique
    import random

    data = payload.model_dump()
    if not data.get("matricule"):
        used = set(db.scalars(select(Person.matricule)).all())
        data["matricule"] = _matricule(random.Random(), used)
    else:
        _check_matricule_unique(db, data["matricule"])
    if data.get("position_id"):
        _check_position_compatible(db, data)
    person = Person(**data)
    db.add(person)
    db.flush()
    add_event(db, person, payload.incorporation_date, "incorporation",
              f"Incorporation ({payload.branch}) — {payload.specialty}")
    add_journal(db, get_simulation(db).current_date, "personnel",
                f"Création du dossier {person.matricule} — {person.first_name} "
                f"{person.last_name} ({get_rank(person.rank_code).label(person.branch)}).",
                person_id=person.id)
    db.commit()
    db.refresh(person)
    return _person_out(db, person)


def _check_position_compatible(db: Session, data: dict):
    position = db.get(Position, data["position_id"])
    if position is None:
        raise HTTPException(404, "Poste inexistant.")
    rank = get_rank(data["rank_code"])
    if rank.level < position.min_rank_level:
        raise HTTPException(422, f"Grade insuffisant pour le poste « {position.title} ».")
    from ..services import ensure_position_free
    try:
        ensure_position_free(db, position)
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@router.get("/{person_id}", response_model=PersonDetail)
def get_person(person_id: int, db: Session = Depends(get_db)):
    person = db.get(Person, person_id)
    if person is None:
        raise HTTPException(404, "Militaire introuvable.")
    detail = PersonDetail.model_validate(person)
    detail.unit_name = person.unit.name if person.unit else None
    detail.position_title = person.position.title if person.position else None
    sim_date = get_simulation(db).current_date
    detail.years_of_service = round((sim_date - person.incorporation_date).days / 365.25, 2)
    detail.grade_seniority = round((sim_date - person.rank_date).days / 365.25, 2)
    detail.age = int((sim_date - person.birth_date).days / 365.25)
    sup = superior_of(db, person)
    if sup is not None:
        detail.superior = {"id": sup.id, "name": f"{sup.first_name} {sup.last_name}",
                           "rank": get_rank(sup.rank_code).label(sup.branch)}
    detail.events = sorted(detail.events, key=lambda e: e.event_date, reverse=True)
    detail.evaluations = sorted(detail.evaluations, key=lambda e: e.eval_date, reverse=True)
    for training in detail.trainings:
        enrollment = db.get(TrainingEnrollment, training.id)
        training.training_name = enrollment.training.name if enrollment and enrollment.training else ""
    return detail


@router.put("/{person_id}", response_model=PersonOut)
def update_person(person_id: int, payload: PersonUpdate, db: Session = Depends(get_db)):
    person = db.get(Person, person_id)
    if person is None:
        raise HTTPException(404, "Militaire introuvable.")
    data = payload.model_dump(exclude_unset=True)
    if "matricule" in data and data["matricule"] and data["matricule"] != person.matricule:
        _check_matricule_unique(db, data["matricule"], exclude_id=person.id)
    changes = []
    watched = ["last_name", "first_name", "birth_date", "branch", "specialty",
               "status", "email", "phone", "personal_number", "notes"]
    for field in watched:
        new_value = data.get(field)
        if new_value is not None and new_value != getattr(person, field):
            changes.append(f"{field}: {getattr(person, field)} → {new_value}")
    for field, value in data.items():
        setattr(person, field, value)
    if changes:
        today = get_simulation(db).current_date
        add_event(db, person, today, "modification_dossier",
                  "Modification du dossier administratif", "; ".join(changes))
        add_journal(db, today, "personnel",
                    f"Dossier de {person.first_name} {person.last_name} modifié "
                    f"({' ; '.join(changes[:3])}).", person_id=person.id)
    db.commit()
    db.refresh(person)
    return _person_out(db, person)


@router.post("/{person_id}/evaluations", response_model=EvaluationOut, status_code=201)
def add_evaluation(person_id: int, payload: EvaluationIn, db: Session = Depends(get_db)):
    person = db.get(Person, person_id)
    if person is None:
        raise HTTPException(404, "Militaire introuvable.")
    evaluation = Evaluation(person_id=person_id, **payload.model_dump())
    db.add(evaluation)
    add_event(db, person, payload.eval_date, "evaluation",
              f"Évaluation professionnelle : {payload.score}/20", payload.comment)
    add_journal(db, payload.eval_date, "personnel",
                f"Évaluation de {person.first_name} {person.last_name} : "
                f"{payload.score}/20.", person_id=person.id)
    db.commit()
    db.refresh(evaluation)
    return evaluation


@router.post("/{person_id}/transfer", response_model=PersonOut)
def transfer(person_id: int, to_unit_id: int, new_position_id: int | None = None,
             reason: str = "", db: Session = Depends(get_db)):
    person = db.get(Person, person_id)
    if person is None:
        raise HTTPException(404, "Militaire introuvable.")
    to_unit = db.get(Unit, to_unit_id)
    if to_unit is None:
        raise HTTPException(404, "Unité de destination introuvable.")
    today = get_simulation(db).current_date
    try:
        transfer_person(db, person, to_unit, new_position_id, today, reason)
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc))
    return _person_out(db, person)


@router.post("/{person_id}/status", response_model=PersonOut)
def change_status(person_id: int, status: str, db: Session = Depends(get_db)):
    from ..models import STATUTS
    person = db.get(Person, person_id)
    if person is None:
        raise HTTPException(404, "Militaire introuvable.")
    if status not in STATUTS:
        raise HTTPException(422, "Statut inconnu.")
    today = get_simulation(db).current_date
    old = person.status
    person.status = status
    add_event(db, person, today, "note_administrative",
              f"Situation administrative : {old} → {status}")
    add_journal(db, today, "personnel",
                f"{person.first_name} {person.last_name} passe en situation "
                f"« {status} ».", person_id=person.id)
    db.commit()
    return _person_out(db, person)


@router.delete("/{person_id}")
def delete_person(person_id: int, db: Session = Depends(get_db)):
    person = db.get(Person, person_id)
    if person is None:
        raise HTTPException(404, "Militaire introuvable.")
    today = get_simulation(db).current_date
    add_journal(db, today, "personnel",
                f"Radiation du dossier {person.matricule} — {person.first_name} "
                f"{person.last_name}.", unit_id=person.unit_id)
    if person.position is not None and person.position.is_command:
        unit = person.position.unit
        if unit and unit.commander_id == person.id:
            unit.commander_id = None
    db.delete(person)
    db.commit()
    return {"deleted": person_id}
