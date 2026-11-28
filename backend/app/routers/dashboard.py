"""Routeur du tableau de bord des effectifs : statistiques et séries temporelles."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (EffectifSnapshot, MutationRequest, Person, Position,
                      PromotionRequest, TrainingEnrollment)
from ..ranks import CATEGORIES, RANKS, get_rank
from ..services import get_simulation

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    today = get_simulation(db).current_date
    people = db.scalars(select(Person).where(Person.status != "en_retraite",
                                             Person.status != "en_attente")).all()
    total = len(people)
    by_rank: dict[str, int] = {}
    by_category: dict[str, int] = {}
    by_branch: dict[str, int] = {}
    by_specialty: dict[str, int] = {}
    by_unit: dict[str, int] = {}
    by_status: dict[str, int] = {}
    officiers = sous_officiers = militaires_rang = 0
    for person in people:
        rank = get_rank(person.rank_code)
        by_rank[rank.label(person.branch)] = by_rank.get(rank.label(person.branch), 0) + 1
        by_category[rank.category] = by_category.get(rank.category, 0) + 1
        by_branch[person.branch] = by_branch.get(person.branch, 0) + 1
        by_specialty[person.specialty] = by_specialty.get(person.specialty, 0) + 1
        if person.unit:
            by_unit[person.unit.name] = by_unit.get(person.unit.name, 0) + 1
        by_status[person.status] = by_status.get(person.status, 0) + 1
        if rank.category in ("OS", "OSUP", "OG"):
            officiers += 1
        elif rank.category == "SO":
            sous_officiers += 1
        else:
            militaires_rang += 1

    candidates = db.scalar(select(func.count(Person.id)).where(Person.status == "en_attente")) or 0

    vacant_positions = 0
    total_positions = 0
    for position in db.scalars(select(Position)).all():
        total_positions += 1
        holder = db.scalar(select(func.count(Person.id)).where(
            Person.position_id == position.id, Person.status != "en_retraite"))
        if not holder:
            vacant_positions += 1

    pending_promotions = db.scalar(select(func.count(PromotionRequest.id)).where(
        PromotionRequest.status.in_(["proposee", "programmee"]))) or 0
    pending_mutations = db.scalar(select(func.count(MutationRequest.id)).where(
        MutationRequest.status.in_(["en_attente", "programmee"]))) or 0
    in_training = db.scalar(select(func.count(TrainingEnrollment.id)).where(
        TrainingEnrollment.status == "en_cours")) or 0

    snapshots = [{
        "date": s.snap_date.isoformat(), "total": s.total,
        "officiers": s.officiers, "sous_officiers": s.sous_officiers,
        "militaires_rang": s.militaires_rang,
    } for s in db.scalars(select(EffectifSnapshot).order_by(EffectifSnapshot.snap_date)).all()]

    rank_order = {rank.code: rank.level for rank in RANKS}
    by_rank_sorted = dict(sorted(
        by_rank.items(),
        key=lambda item: next((r.level for r in RANKS
                               if r.label("Terre") == item[0] or item[0]
                               in [r.labels.get(b, r.labels["Terre"]) for b in r.labels]), 0)))
    return {
        "game_date": today.isoformat(),
        "total": total,
        "candidates": candidates,
        "officiers": officiers,
        "sous_officiers": sous_officiers,
        "militaires_rang": militaires_rang,
        "by_rank": [{"rank": k, "count": v} for k, v in
                    sorted(by_rank.items(), key=lambda kv: -kv[1])],
        "by_category": [{"category": CATEGORIES.get(k, k), "code": k, "count": v}
                        for k, v in by_category.items()],
        "by_branch": [{"branch": k, "count": v} for k, v in
                      sorted(by_branch.items(), key=lambda kv: -kv[1])],
        "by_specialty": [{"specialty": k, "count": v} for k, v in
                         sorted(by_specialty.items(), key=lambda kv: -kv[1])],
        "by_unit": [{"unit": k, "count": v} for k, v in
                    sorted(by_unit.items(), key=lambda kv: -kv[1])[:15]],
        "by_status": by_status,
        "vacant_positions": vacant_positions,
        "total_positions": total_positions,
        "pending_promotions": pending_promotions,
        "pending_mutations": pending_mutations,
        "in_training": in_training,
        "snapshots": snapshots,
    }
