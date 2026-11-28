"""Routeur des promotions : éligibilité, propositions, décisions, historique."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import Person, PromotionRequest
from ..ranks import get_rank, next_rank, rank_label
from ..schemas import PromotionCreate, PromotionDecision, PromotionOut
from ..services import (apply_promotion, eligibility_report,
                        get_simulation, promotion_rules)

router = APIRouter(prefix="/promotions", tags=["promotions"])


def _out(request: PromotionRequest) -> PromotionOut:
    out = PromotionOut.model_validate(request)
    if request.person:
        out.person_name = (f"{request.person.last_name} {request.person.first_name}")
    return out


@router.get("", response_model=list[PromotionOut])
def list_promotions(status: str | None = None, db: Session = Depends(get_db)):
    query = select(PromotionRequest).options(joinedload(PromotionRequest.person))
    if status:
        query = query.where(PromotionRequest.status == status)
    return [_out(r) for r in db.scalars(query.order_by(PromotionRequest.request_date.desc())).all()]


@router.get("/eligible")
def eligible_personnel(unit_id: int | None = None, db: Session = Depends(get_db)):
    """Militaires susceptibles d'être promus, avec rapport d'éligibilité détaillé."""
    rules = promotion_rules(db)
    today = get_simulation(db).current_date
    query = select(Person).where(Person.status != "en_retraite", Person.status != "en_attente")
    if unit_id is not None:
        query = query.where(Person.unit_id == unit_id)
    result = []
    for person in db.scalars(query.order_by(Person.rank_date)).all():
        target = next_rank(person.rank_code)
        if target is None:
            continue
        report = eligibility_report(db, person, today, rules)
        result.append({
            "person_id": person.id,
            "matricule": person.matricule,
            "name": f"{person.last_name} {person.first_name}",
            "branch": person.branch,
            "unit": person.unit.name if person.unit else None,
            "status": person.status,
            "current_rank": person.rank_code,
            "current_rank_label": get_rank(person.rank_code).label(person.branch),
            "target_rank": report["target"],
            "target_rank_label": rank_label(report["target"], person.branch) if report["target"] else None,
            "eligible": report["eligible"],
            "blockers": report["blockers"],
            "grade_years": report["grade_years"],
            "service_years": report["service_years"],
            "avg_evaluation": report["avg_evaluation"],
            "quota_remaining": report["quota_remaining"],
        })
    return result


@router.post("", response_model=PromotionOut, status_code=201)
def propose_promotion(payload: PromotionCreate, db: Session = Depends(get_db)):
    person = db.get(Person, payload.person_id)
    if person is None:
        raise HTTPException(404, "Militaire introuvable.")
    target = next_rank(person.rank_code)
    if target is None:
        raise HTTPException(422, "Aucun grade supérieur disponible.")
    existing = db.scalar(select(PromotionRequest).where(
        PromotionRequest.person_id == person.id,
        PromotionRequest.status.in_(["proposee", "programmee"])))
    if existing is not None:
        raise HTTPException(409, "Une promotion est déjà en cours pour ce militaire.")
    today = get_simulation(db).current_date
    status = "programmee" if (payload.scheduled_date and payload.scheduled_date > today) \
        else "proposee"
    request = PromotionRequest(person_id=person.id, from_rank=person.rank_code,
                               to_rank=target.code, request_date=today,
                               status=status, scheduled_date=payload.scheduled_date,
                               comment=payload.comment)
    db.add(request)
    db.commit()
    db.refresh(request)
    return _out(request)


@router.post("/{request_id}/decision", response_model=PromotionOut)
def decide_promotion(request_id: int, payload: PromotionDecision, db: Session = Depends(get_db)):
    request = db.get(PromotionRequest, request_id)
    if request is None:
        raise HTTPException(404, "Demande introuvable.")
    if request.status not in ("proposee", "programmee"):
        raise HTTPException(422, f"Décision impossible : demande déjà « {request.status} ».")
    person = db.get(Person, request.person_id)
    today = get_simulation(db).current_date
    if payload.decision == "refusee":
        request.status = "refusee"
        request.decision_date = today
        request.comment = f"{request.comment} | {payload.comment}".strip(" |")
        db.commit()
        return _out(request)
    if payload.decision != "validee":
        raise HTTPException(422, "Décision inconnue (validee ou refusee).")
    if person is None or person.status == "en_retraite":
        raise HTTPException(422, "Militaire indisponible.")
    if person.rank_code != request.from_rank:
        raise HTTPException(422, "Le grade du militaire a changé depuis la proposition : "
                                 "demande obsolète, à annuler et reproduire.")
    rules = promotion_rules(db)
    report = eligibility_report(db, person, today, rules)
    if not report["eligible"]:
        raise HTTPException(422, "Conditions d'avancement non réunies : "
                                 + " ; ".join(report["blockers"]))
    scheduled = payload.scheduled_date or request.scheduled_date or today
    request.comment = f"{request.comment} | {payload.comment}".strip(" |")
    if scheduled > today:
        request.status = "programmee"
        request.scheduled_date = scheduled
        request.decision_date = today
    else:
        apply_promotion(db, person, request.to_rank, today, request.comment)
        request.status = "validee"
        request.decision_date = today
    db.commit()
    db.refresh(request)
    return _out(request)
