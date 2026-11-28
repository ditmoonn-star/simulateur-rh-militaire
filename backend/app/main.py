"""Point d'entrée FastAPI du simulateur de gestion RH militaire."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import Base, SessionLocal, engine
from .models import Person
from .routers import (backup, dashboard, mutations, personnel, positions,
                      promotions, recruitment, system, units)
from .seed import seed_all
from .services import add_journal, get_simulation

app = FastAPI(title="Simulateur RH — Armée française",
              version="1.0.0",
              description="Simulateur de gestion administrative du personnel militaire.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173",
                   "http://localhost:8000", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (personnel.router, units.router, positions.router, promotions.router,
               mutations.router, recruitment.router, dashboard.router,
               system.router, backup.router):
    app.include_router(router, prefix="/api")


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        count = db.query(Person).count()
        if count == 0:
            seed_all(db, total=500)
        else:
            get_simulation(db)
            db.commit()
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok", "app": "simulateur-rh-militaire", "version": "1.0.0"}


# Sert le build de production du frontend s'il est présent (déploiement simple)
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
