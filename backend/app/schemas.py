"""Schémas Pydantic (validation des entrées / sérialisation des sorties)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .models import STATUTS, UNIT_TYPES
from .ranks import BRANCHES, RANKS_BY_CODE


class RankOut(BaseModel):
    code: str
    category: str
    category_label: str
    level: int
    labels: dict[str, str]


class PersonBase(BaseModel):
    last_name: str = Field(min_length=1, max_length=80)
    first_name: str = Field(min_length=1, max_length=80)
    birth_date: date
    incorporation_date: date
    branch: str = "Terre"
    specialty: str = "Infanterie"
    status: str = "en_activite"
    rank_code: str
    rank_date: date
    unit_id: int | None = None
    position_id: int | None = None
    position_start_date: date | None = None
    personal_number: str = ""
    email: str = ""
    phone: str = ""
    notes: str = ""

    @field_validator("rank_code")
    @classmethod
    def rank_exists(cls, v: str) -> str:
        if v not in RANKS_BY_CODE:
            raise ValueError(f"Grade inconnu : {v}")
        return v

    @field_validator("status")
    @classmethod
    def status_valid(cls, v: str) -> str:
        if v not in STATUTS:
            raise ValueError(f"Statut inconnu : {v}")
        return v

    @field_validator("branch")
    @classmethod
    def branch_valid(cls, v: str) -> str:
        if v not in BRANCHES:
            raise ValueError(f"Armée inconnue : {v}")
        return v

    @field_validator("incorporation_date")
    @classmethod
    def incorporation_after_birth(cls, v: date, info):
        birth = info.data.get("birth_date")
        if birth and v < birth:
            raise ValueError("La date d'incorporation précède la date de naissance")
        return v


class PersonCreate(PersonBase):
    matricule: str | None = None


class PersonUpdate(PersonBase):
    pass


class EvaluationIn(BaseModel):
    eval_date: date
    score: float = Field(ge=0, le=20)
    evaluator: str = ""
    comment: str = ""


class EvaluationOut(EvaluationIn):
    id: int
    model_config = ConfigDict(from_attributes=True)


class CareerEventOut(BaseModel):
    id: int
    event_date: date
    event_type: str
    title: str
    description: str = ""
    extra: dict = Field(default_factory=dict)
    model_config = ConfigDict(from_attributes=True)


class TrainingEnrollmentOut(BaseModel):
    id: int
    training_id: int
    training_name: str = ""
    start_date: date
    end_date: date
    status: str
    model_config = ConfigDict(from_attributes=True)


class PersonOut(BaseModel):
    id: int
    matricule: str
    last_name: str
    first_name: str
    birth_date: date
    incorporation_date: date
    branch: str
    specialty: str
    status: str
    rank_code: str
    rank_date: date
    unit_id: int | None
    position_id: int | None
    position_start_date: date | None
    personal_number: str = ""
    email: str = ""
    phone: str = ""
    notes: str = ""
    unit_name: str | None = None
    position_title: str | None = None
    model_config = ConfigDict(from_attributes=True)


class PersonDetail(PersonOut):
    events: list[CareerEventOut] = []
    evaluations: list[EvaluationOut] = []
    trainings: list[TrainingEnrollmentOut] = []
    superior: dict | None = None
    years_of_service: float = 0
    grade_seniority: float = 0
    age: int = 0


class UnitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    unit_type: str
    parent_id: int | None = None
    garrison: str = ""
    theoretical_strength: int = Field(default=0, ge=0)
    notes: str = ""

    @field_validator("unit_type")
    @classmethod
    def type_valid(cls, v: str) -> str:
        if v not in UNIT_TYPES:
            raise ValueError(f"Type d'unité inconnu : {v}")
        return v


class UnitUpdate(BaseModel):
    name: str | None = None
    unit_type: str | None = None
    parent_id: int | None = None
    garrison: str | None = None
    theoretical_strength: int | None = None
    notes: str | None = None


class UnitOut(BaseModel):
    id: int
    name: str
    unit_type: str
    parent_id: int | None
    garrison: str
    theoretical_strength: int
    notes: str
    model_config = ConfigDict(from_attributes=True)


class PositionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    unit_id: int
    min_rank_level: int = Field(ge=1, le=21)
    is_command: bool = False


class PositionOut(BaseModel):
    id: int
    title: str
    unit_id: int
    unit_name: str | None = None
    min_rank_level: int
    is_command: bool
    start_date: date | None
    end_date: date | None
    holder: PersonOut | None = None
    model_config = ConfigDict(from_attributes=True)


class PromotionCreate(BaseModel):
    person_id: int
    scheduled_date: date | None = None
    comment: str = ""


class PromotionDecision(BaseModel):
    decision: str  # validee | refusee
    scheduled_date: date | None = None
    comment: str = ""


class PromotionOut(BaseModel):
    id: int
    person_id: int
    from_rank: str
    to_rank: str
    request_date: date
    scheduled_date: date | None
    status: str
    decision_date: date | None
    comment: str
    person_name: str | None = None
    model_config = ConfigDict(from_attributes=True)


class MutationCreate(BaseModel):
    person_ids: list[int] = Field(min_length=1)
    to_unit_id: int
    new_position_id: int | None = None
    reason: str = ""
    scheduled_date: date | None = None


class MutationDecision(BaseModel):
    decision: str  # validee | refusee | programmee
    scheduled_date: date | None = None
    comment: str = ""


class MutationOut(BaseModel):
    id: int
    person_id: int
    from_unit_id: int | None
    to_unit_id: int
    new_position_id: int | None
    reason: str
    request_date: date
    scheduled_date: date | None
    status: str
    decision_date: date | None
    comment: str
    person_name: str | None = None
    model_config = ConfigDict(from_attributes=True)


class PositionAction(BaseModel):
    person_id: int


class IncorporateIn(BaseModel):
    candidate_id: int
    unit_id: int
    rank_code: str
    incorporation_date: date
    specialty: str | None = None
    training_id: int | None = None


class JournalOut(BaseModel):
    id: int
    entry_date: date
    category: str
    message: str
    person_id: int | None
    unit_id: int | None
    model_config = ConfigDict(from_attributes=True)


class SimulationOut(BaseModel):
    current_date: date
    speed: int
    paused: bool
    auto_promotion: bool


class SimulationAdvance(BaseModel):
    days: int = Field(ge=1, le=400)


class SettingsOut(BaseModel):
    rules: dict[str, Any]
    simulation: dict[str, Any]


class SettingsIn(BaseModel):
    rules: dict[str, Any] | None = None
    simulation: dict[str, Any] | None = None
