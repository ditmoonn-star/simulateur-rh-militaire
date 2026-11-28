"""Routeurs : simulation temporelle, journal, grades, paramètres."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import JournalEntry, Person, Settings, SimulationState
from ..ranks import ranks_payload
from ..schemas import (JournalOut, SettingsIn, SettingsOut, SimulationAdvance,
                       SimulationOut)
from ..services import (get_simulation, promotion_rules, snapshot_effectifs, tick)

router = APIRouter(tags=["system"])


@router.get("/ranks")
def get_ranks():
    return ranks_payload()


@router.get("/simulation", response_model=SimulationOut)
def read_simulation(db: Session = Depends(get_db)):
    state = get_simulation(db)
    settings = db.get(Settings, 1)
    return SimulationOut(current_date=state.current_date, speed=state.speed,
                         paused=state.paused,
                         auto_promotion=bool((settings.get("simulation") or {})
                                             .get("auto_promotion", False))
                         if settings else False)


@router.post("/simulation/advance", response_model=SimulationOut)
def advance(payload: SimulationAdvance, db: Session = Depends(get_db)):
    tick(db, payload.days)
    return read_simulation(db)


@router.put("/simulation", response_model=SimulationOut)
def update_simulation(payload: dict, db: Session = Depends(get_db)):
    state = get_simulation(db)
    settings = db.get(Settings, 1)
    if settings is None:
        from ..services import default_settings
        settings = Settings(id=1, data=default_settings())
        db.add(settings)
    if "speed" in payload:
        state.speed = max(1, min(120, int(payload["speed"])))
    if "paused" in payload:
        state.paused = bool(payload["paused"])
    if "auto_promotion" in payload:
        sim = dict(settings.get("simulation") or {})
        sim["auto_promotion"] = bool(payload["auto_promotion"])
        settings.set("simulation", sim)
    db.commit()
    return read_simulation(db)


@router.get("/journal", response_model=list[JournalOut])
def read_journal(category: str | None = None, person_id: int | None = None,
                 limit: int = 200, offset: int = 0, db: Session = Depends(get_db)):
    query = select(JournalEntry).order_by(JournalEntry.entry_date.desc(),
                                          JournalEntry.id.desc())
    if category:
        query = query.where(JournalEntry.category == category)
    if person_id is not None:
        query = query.where(JournalEntry.person_id == person_id)
    return db.scalars(query.limit(limit).offset(offset)).all()


@router.get("/journal/categories")
def journal_categories(db: Session = Depends(get_db)):
    rows = db.execute(select(JournalEntry.category).distinct()).scalars().all()
    return sorted(rows)


@router.get("/settings", response_model=SettingsOut)
def read_settings(db: Session = Depends(get_db)):
    settings = db.get(Settings, 1)
    if settings is None:
        from ..services import default_settings
        settings = Settings(id=1, data=default_settings())
        db.add(settings)
        db.commit()
    return SettingsOut(rules=promotion_rules(db),
                       simulation=settings.get("simulation") or {})


@router.put("/settings", response_model=SettingsOut)
def update_settings(payload: SettingsIn, db: Session = Depends(get_db)):
    settings = db.get(Settings, 1)
    if settings is None:
        from ..services import default_settings
        settings = Settings(id=1, data=default_settings())
        db.add(settings)
    if payload.rules is not None:
        settings.set("promotion_rules", payload.rules)
    if payload.simulation is not None:
        settings.set("simulation", payload.simulation)
    db.commit()
    return read_settings(db)


@router.post("/settings/reset")
def reset_settings(db: Session = Depends(get_db)):
    from ..services import default_settings
    settings = db.get(Settings, 1)
    if settings is None:
        settings = Settings(id=1)
        db.add(settings)
    settings.data = default_settings()
    db.commit()
    return read_settings(db)
