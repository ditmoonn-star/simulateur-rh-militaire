"""Routeur des mutations : demandes, validation hiérarchique, exécution."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import MutationRequest, Person, Position, Unit
from ..schemas import MutationCreate, MutationDecision, MutationOut
from ..services import get_simulation, transfer_person

router = APIRouter(prefix="/mutations", tags=["mutations"])


def _out(request: MutationRequest, db: Session) -> MutationOut:
    out = MutationOut.model_validate(request)
    if request.person:
        out.person_name = f"{request.person.last_name} {request.person.first_name}"
    return out


@router.get("", response_model=list[MutationOut])
def list_mutations(status: str | None = None, db: Session = Depends(get_db)):
    query = select(MutationRequest).options(joinedload(MutationRequest.person))
    if status:
        query = query.where(MutationRequest.status == status)
    return [_out(r, db) for r in
            db.scalars(query.order_by(MutationRequest.request_date.desc())).all()]


@router.post("", response_model=list[MutationOut], status_code=201)
def propose_mutations(payload: MutationCreate, db: Session = Depends(get_db)):
    to_unit = db.get(Unit, payload.to_unit_id)
    if to_unit is None:
        raise HTTPException(404, "Unité de destination introuvable.")
    position = None
    if payload.new_position_id is not None:
        position = db.get(Position, payload.new_position_id)
        if position is None:
            raise HTTPException(404, "Poste de destination introuvable.")
        if position.unit_id != to_unit.id:
            raise HTTPException(422, "Le poste de destination n'appartient pas à "
                                     "l'unité de destination.")
    today = get_simulation(db).current_date
    created: list[MutationRequest] = []
    for person_id in payload.person_ids:
        person = db.get(Person, person_id)
        if person is None:
            raise HTTPException(404, f"Militaire {person_id} introuvable.")
        if person.status == "en_retraite":
            raise HTTPException(422, f"{person.last_name} est en retraite.")
        existing = db.scalar(select(MutationRequest).where(
            MutationRequest.person_id == person.id,
            MutationRequest.status.in_(["en_attente", "programmee"])))
        if existing is not None:
            raise HTTPException(409, f"Une mutation est déjà en attente pour "
                                     f"{person.last_name}.")
        status = "programmee" if (payload.scheduled_date and payload.scheduled_date > today) \
            else "en_attente"
        request = MutationRequest(person_id=person.id, from_unit_id=person.unit_id,
                                  to_unit_id=to_unit.id,
                                  new_position_id=payload.new_position_id,
                                  reason=payload.reason, request_date=today,
                                  scheduled_date=payload.scheduled_date, status=status)
        db.add(request)
        created.append(request)
    db.commit()
    for request in created:
        db.refresh(request)
    return [_out(r, db) for r in created]


@router.post("/{request_id}/decision", response_model=MutationOut)
def decide_mutation(request_id: int, payload: MutationDecision, db: Session = Depends(get_db)):
    request = db.get(MutationRequest, request_id)
    if request is None:
        raise HTTPException(404, "Demande introuvable.")
    if request.status not in ("en_attente", "programmee"):
        raise HTTPException(422, f"Décision impossible : demande déjà « {request.status} ».")
    today = get_simulation(db).current_date
    person = db.get(Person, request.person_id)
    to_unit = db.get(Unit, request.to_unit_id)
    if payload.decision == "refusee":
        request.status = "refusee"
        request.decision_date = today
        request.comment = f"{request.comment} | {payload.comment}".strip(" |")
        db.commit()
        return _out(request, db)
    if payload.decision not in ("validee", "programmee"):
        raise HTTPException(422, "Décision inconnue.")
    if person is None or to_unit is None:
        raise HTTPException(422, "Militaire ou unité de destination introuvable.")
    scheduled = payload.scheduled_date or request.scheduled_date or today
    request.comment = f"{request.comment} | {payload.comment}".strip(" |")
    request.decision_date = today
    if scheduled > today or payload.decision == "programmee":
        request.status = "programmee"
        request.scheduled_date = scheduled
        person.status = "en_mutation"
        db.commit()
        return _out(request, db)
    try:
        transfer_person(db, person, to_unit, request.new_position_id, today,
                        request.reason or "Mutation validée")
        person.status = "en_activite"
        request.status = "executee"
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc))
    return _out(request, db)
