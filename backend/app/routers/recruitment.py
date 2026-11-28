"""Routeur recrutement & formations : candidats, incorporation, stages."""

from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import (Person, TrainingDef, TrainingEnrollment, Unit, STATUTS)
from ..ranks import RANKS_BY_CODE, get_rank
from ..schemas import IncorporateIn
from ..seed import create_candidates, seed_person
from ..services import add_event, add_journal, get_simulation

router = APIRouter(prefix="/recruitment", tags=["recruitment"])


@router.get("/candidates")
def list_candidates(db: Session = Depends(get_db)):
    people = db.scalars(select(Person).where(Person.status == "en_attente")
                        .order_by(Person.last_name)).all()
    return [{
        "id": p.id, "matricule": p.matricule,
        "name": f"{p.last_name} {p.first_name}",
        "birth_date": p.birth_date, "branch": p.branch, "specialty": p.specialty,
        "age": int((get_simulation(db).current_date - p.birth_date).days / 365.25),
    } for p in people]


@router.post("/generate")
def generate_candidates(count: int = 6, db: Session = Depends(get_db)):
    if not 1 <= count <= 100:
        raise HTTPException(422, "Générez entre 1 et 100 recrues.")
    today = get_simulation(db).current_date
    created = create_candidates(db, count, today)
    add_journal(db, today, "recrutement",
                f"{created} candidat(s) généré(s) en attente d'affectation.")
    db.commit()
    return {"created": created}


@router.post("/incorporate")
def incorporate(payload: IncorporateIn, db: Session = Depends(get_db)):
    candidate = db.get(Person, payload.candidate_id)
    if candidate is None:
        raise HTTPException(404, "Candidat introuvable.")
    if candidate.status != "en_attente":
        raise HTTPException(422, "Ce dossier n'est plus en attente d'affectation.")
    if payload.rank_code not in RANKS_BY_CODE:
        raise HTTPException(422, "Grade initial inconnu.")
    if get_rank(payload.rank_code).category not in ("MR", "SO"):
        raise HTTPException(422, "Un militaire du rang ou sous-officier est requis "
                                 "à l'incorporation.")
    unit = db.get(Unit, payload.unit_id)
    if unit is None:
        raise HTTPException(404, "Unité d'affectation introuvable.")
    today = get_simulation(db).current_date
    candidate.rank_code = payload.rank_code
    candidate.rank_date = payload.incorporation_date
    candidate.unit_id = unit.id
    candidate.specialty = payload.specialty or candidate.specialty
    candidate.status = "en_formation" if payload.training_id else "en_activite"
    add_event(db, candidate, payload.incorporation_date, "incorporation",
              f"Incorporation au {unit.name}",
              f"Grade initial : {get_rank(payload.rank_code).label(candidate.branch)}")
    add_journal(db, today, "recrutement",
                f"{get_rank(candidate.rank_code).label(candidate.branch)} "
                f"{candidate.last_name} {candidate.first_name} est incorporé(e) au "
                f"{unit.name}.", person_id=candidate.id, unit_id=unit.id)
    if payload.training_id:
        training = db.get(TrainingDef, payload.training_id)
        if training is None:
            raise HTTPException(404, "Formation introuvable.")
        enrollment = TrainingEnrollment(
            person_id=candidate.id, training_id=training.id, start_date=today,
            end_date=today + timedelta(days=training.duration_days), status="en_cours")
        db.add(enrollment)
        add_event(db, candidate, today, "formation",
                  f"En formation : {training.name}")
    db.commit()
    return {"incorporated": candidate.id, "unit": unit.name}


class TrainingCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    specialty: str = ""
    duration_days: int = Field(default=30, ge=1, le=730)
    description: str = ""


@router.get("/trainings")
def list_trainings(db: Session = Depends(get_db)):
    return [{
        "id": t.id, "name": t.name, "specialty": t.specialty,
        "duration_days": t.duration_days, "description": t.description,
    } for t in db.scalars(select(TrainingDef).order_by(TrainingDef.name)).all()]


@router.post("/trainings", status_code=201)
def create_training(payload: TrainingCreate, db: Session = Depends(get_db)):
    training = TrainingDef(**payload.model_dump())
    db.add(training)
    db.commit()
    db.refresh(training)
    return {"id": training.id, "name": training.name}


@router.get("/enrollments")
def list_enrollments(status: str = "en_cours", db: Session = Depends(get_db)):
    rows = db.scalars(select(TrainingEnrollment)
                      .options(joinedload(TrainingEnrollment.person),
                               joinedload(TrainingEnrollment.training))
                      .where(TrainingEnrollment.status == status)).all()
    return [{
        "id": e.id, "person_id": e.person_id,
        "person_name": f"{e.person.last_name} {e.person.first_name}" if e.person else "",
        "training_name": e.training.name if e.training else "",
        "start_date": e.start_date, "end_date": e.end_date, "status": e.status,
    } for e in rows]


@router.post("/enroll")
def enroll(person_id: int, training_id: int, db: Session = Depends(get_db)):
    person = db.get(Person, person_id)
    if person is None:
        raise HTTPException(404, "Militaire introuvable.")
    if person.status not in ("en_activite", "en_attente"):
        raise HTTPException(422, "Ce militaire n'est pas disponible pour une formation.")
    training = db.get(TrainingDef, training_id)
    if training is None:
        raise HTTPException(404, "Formation introuvable.")
    today = get_simulation(db).current_date
    db.add(TrainingEnrollment(person_id=person.id, training_id=training.id,
                              start_date=today,
                              end_date=today + timedelta(days=training.duration_days),
                              status="en_cours"))
    person.status = "en_formation"
    add_event(db, person, today, "formation", f"En formation : {training.name}")
    add_journal(db, today, "formation",
                f"{person.first_name} {person.last_name} débute la formation "
                f"« {training.name} ».", person_id=person.id)
    db.commit()
    return {"enrolled": person_id}


@router.post("/enrollments/{enrollment_id}/validate")
def validate_enrollment(enrollment_id: int, db: Session = Depends(get_db)):
    enrollment = db.get(TrainingEnrollment, enrollment_id)
    if enrollment is None:
        raise HTTPException(404, "Inscription introuvable.")
    if enrollment.status != "en_cours":
        raise HTTPException(422, "Formation déjà clôturée.")
    enrollment.status = "termine"
    person = db.get(Person, enrollment.person_id)
    training = db.get(TrainingDef, enrollment.training_id)
    if person is not None:
        if person.status == "en_formation":
            person.status = "en_activite"
        today = get_simulation(db).current_date
        add_event(db, person, today, "formation",
                  f"Formation validée : {training.name if training else ''}")
        add_journal(db, today, "formation",
                    f"Formation « {training.name if training else ''} » validée pour "
                    f"{person.first_name} {person.last_name}.", person_id=person.id)
    db.commit()
    return {"validated": enrollment_id}
