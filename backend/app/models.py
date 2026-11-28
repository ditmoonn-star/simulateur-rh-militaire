"""Modèles ORM du simulateur de gestion RH militaire."""

from __future__ import annotations

import json
from datetime import date, datetime

from sqlalchemy import (JSON, Date, DateTime, Float, ForeignKey, Integer,
                        String, Text, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

# Situations administratives possibles
STATUTS = [
    "en_activite",
    "en_formation",
    "en_mutation",
    "en_disponibilite",
    "en_attente",          # en attente d'affectation (recrue non incorporée)
    "en_retraite",
]

UNIT_TYPES = ["etat_major", "regiment", "bataillon", "compagnie", "section", "groupe"]

EVENT_TYPES = [
    "incorporation", "promotion", "mutation", "nomination", "relevage_fonction",
    "formation", "decoration", "evaluation", "disponibilite", "retraite",
    "modification_dossier", "note_administrative",
]


class Unit(Base):
    __tablename__ = "units"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    unit_type: Mapped[str] = mapped_column(String(40), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"), nullable=True)
    commander_id: Mapped[int | None] = mapped_column(ForeignKey("persons.id", use_alter=True), nullable=True)
    garrison: Mapped[str] = mapped_column(String(120), default="")
    theoretical_strength: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[date] = mapped_column(Date, default=date.today)

    parent: Mapped["Unit | None"] = relationship(remote_side=[id], backref="children")
    members: Mapped[list["Person"]] = relationship(back_populates="unit", foreign_keys="Person.unit_id")


class Position(Base):
    """Poste de commandement ou de responsabilité (fonction occupée)."""

    __tablename__ = "positions"
    __table_args__ = (UniqueConstraint("unit_id", "title", name="uq_position_unit_title"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), nullable=False)
    min_rank_level: Mapped[int] = mapped_column(Integer, nullable=False)
    is_command: Mapped[bool] = mapped_column(default=False)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    unit: Mapped[Unit] = relationship()


class Person(Base):
    """Dossier individuel d'un militaire."""

    __tablename__ = "persons"

    id: Mapped[int] = mapped_column(primary_key=True)
    matricule: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    last_name: Mapped[str] = mapped_column(String(80), nullable=False)
    first_name: Mapped[str] = mapped_column(String(80), nullable=False)
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    incorporation_date: Mapped[date] = mapped_column(Date, nullable=False)
    branch: Mapped[str] = mapped_column(String(40), nullable=False, default="Terre")
    specialty: Mapped[str] = mapped_column(String(80), nullable=False, default="Infanterie")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="en_activite")
    rank_code: Mapped[str] = mapped_column(String(40), nullable=False)
    rank_date: Mapped[date] = mapped_column(Date, nullable=False)
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"), nullable=True)
    position_id: Mapped[int | None] = mapped_column(ForeignKey("positions.id"), nullable=True)
    position_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    personal_number: Mapped[str] = mapped_column(String(40), default="")
    email: Mapped[str] = mapped_column(String(120), default="")
    phone: Mapped[str] = mapped_column(String(40), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    unit: Mapped[Unit | None] = relationship(back_populates="members", foreign_keys=[unit_id])
    position: Mapped[Position | None] = relationship()
    events: Mapped[list["CareerEvent"]] = relationship(back_populates="person", cascade="all, delete-orphan")
    evaluations: Mapped[list["Evaluation"]] = relationship(back_populates="person", cascade="all, delete-orphan")
    trainings: Mapped[list["TrainingEnrollment"]] = relationship(back_populates="person", cascade="all, delete-orphan")

    def full_name(self) -> str:
        return f"{self.rank_code} {self.last_name}"


class CareerEvent(Base):
    """Entrée chronologique de l'historique de carrière d'un militaire."""

    __tablename__ = "career_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), nullable=False, index=True)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    extra: Mapped[dict] = mapped_column(JSON, default=dict)

    person: Mapped[Person] = relationship(back_populates="events")


class Evaluation(Base):
    __tablename__ = "evaluations"

    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), nullable=False, index=True)
    eval_date: Mapped[date] = mapped_column(Date, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)  # note sur 20
    evaluator: Mapped[str] = mapped_column(String(120), default="")
    comment: Mapped[str] = mapped_column(Text, default="")

    person: Mapped[Person] = relationship(back_populates="evaluations")


class TrainingDef(Base):
    __tablename__ = "training_defs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    specialty: Mapped[str] = mapped_column(String(80), default="")
    duration_days: Mapped[int] = mapped_column(Integer, default=30)
    description: Mapped[str] = mapped_column(Text, default="")


class TrainingEnrollment(Base):
    __tablename__ = "training_enrollments"

    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), nullable=False, index=True)
    training_id: Mapped[int] = mapped_column(ForeignKey("training_defs.id"), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="en_cours")  # en_cours | termine

    person: Mapped[Person] = relationship(back_populates="trainings")
    training: Mapped[TrainingDef] = relationship()


class PromotionRequest(Base):
    __tablename__ = "promotion_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), nullable=False, index=True)
    from_rank: Mapped[str] = mapped_column(String(40), nullable=False)
    to_rank: Mapped[str] = mapped_column(String(40), nullable=False)
    request_date: Mapped[date] = mapped_column(Date, nullable=False)
    scheduled_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="proposee")  # proposee|programmee|validee|refusee
    decision_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    comment: Mapped[str] = mapped_column(Text, default="")

    person: Mapped[Person] = relationship()


class MutationRequest(Base):
    __tablename__ = "mutation_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), nullable=False, index=True)
    from_unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"), nullable=True)
    to_unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), nullable=False)
    new_position_id: Mapped[int | None] = mapped_column(ForeignKey("positions.id"), nullable=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    request_date: Mapped[date] = mapped_column(Date, nullable=False)
    scheduled_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="en_attente")  # en_attente|programmee|executee|refusee
    decision_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    comment: Mapped[str] = mapped_column(Text, default="")

    person: Mapped[Person] = relationship()


class JournalEntry(Base):
    """Journal administratif global (toutes décisions)."""

    __tablename__ = "journal_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    person_id: Mapped[int | None] = mapped_column(ForeignKey("persons.id"), nullable=True)
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"), nullable=True)

    person: Mapped[Person | None] = relationship()
    unit: Mapped[Unit | None] = relationship()


class EffectifSnapshot(Base):
    __tablename__ = "effectif_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    snap_date: Mapped[date] = mapped_column(Date, nullable=False, unique=True)
    total: Mapped[int] = mapped_column(Integer, default=0)
    officiers: Mapped[int] = mapped_column(Integer, default=0)
    sous_officiers: Mapped[int] = mapped_column(Integer, default=0)
    militaires_rang: Mapped[int] = mapped_column(Integer, default=0)


class SimulationState(Base):
    __tablename__ = "simulation_state"

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    current_date: Mapped[date] = mapped_column(Date, nullable=False)
    speed: Mapped[int] = mapped_column(Integer, default=1)  # jours simulés par tick
    paused: Mapped[bool] = mapped_column(default=True)
    auto_promotion: Mapped[bool] = mapped_column(default=False)


class Settings(Base):
    """Paramètres et règles administratives configurables (JSON sérialisé)."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    data: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    def get(self, key: str, default=None):
        return (self.data or {}).get(key, default)

    def set(self, key: str, value):
        self.data = dict(self.data or {})
        self.data[key] = value


def dump_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)
