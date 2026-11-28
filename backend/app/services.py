"""Logique métier : hiérarchie, promotions, mutations, nominations, simulation.

Toutes les opérations administratives passent par ce module afin de garantir
la cohérence des données (unicité des grades, unicité des titulaires de poste,
absence de boucle hiérarchique, journalisation systématique).
"""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import (CareerEvent, EffectifSnapshot, Evaluation, JournalEntry,
                     MutationRequest, Person, Position, PromotionRequest,
                     Settings, SimulationState, TrainingDef,
                     TrainingEnrollment, STATUTS, Unit)
from .ranks import (DEFAULT_GRADE_SENIORITY, RANKS, RANKS_BY_CODE,
                    category_label, get_rank, next_rank)


# ---------------------------------------------------------------------------
# Journal
# ---------------------------------------------------------------------------

def add_journal(db: Session, entry_date: date, category: str, message: str,
                person_id: int | None = None, unit_id: int | None = None) -> JournalEntry:
    entry = JournalEntry(entry_date=entry_date, category=category, message=message,
                         person_id=person_id, unit_id=unit_id)
    db.add(entry)
    return entry


def add_event(db: Session, person: Person, event_date: date, event_type: str,
              title: str, description: str = "", extra: dict | None = None) -> CareerEvent:
    event = CareerEvent(person_id=person.id, event_date=event_date, event_type=event_type,
                        title=title, description=description, extra=extra or {})
    db.add(event)
    return event


# ---------------------------------------------------------------------------
# Hiérarchie
# ---------------------------------------------------------------------------

def unit_chain(db: Session, unit: Unit | None) -> list[Unit]:
    """Retourne la chaîne d'unités de `unit` vers la racine."""
    chain: list[Unit] = []
    seen: set[int] = set()
    current = unit
    while current is not None and current.id not in seen:
        seen.add(current.id)
        chain.append(current)
        current = current.parent
    return chain


def ancestors_of(db: Session, unit_id: int | None) -> list[Unit]:
    if unit_id is None:
        return []
    unit = db.get(Unit, unit_id)
    return unit_chain(db, unit) if unit else []


def superior_of(db: Session, person: Person) -> Person | None:
    """Supérieur hiérarchique direct : commandant de l'unité de rattachement ;
    si le militaire commande lui-même son unité, on remonte à l'unité mère."""
    unit = person.unit
    if unit is None:
        return None
    if unit.commander_id == person.id:
        parent = unit.parent
        if parent is None:
            return None
        return db.get(Person, parent.commander_id) if parent.commander_id else None
    return db.get(Person, unit.commander_id) if unit.commander_id else None


def check_unit_parent_no_cycle(db: Session, unit: "Unit", new_parent_id: int | None) -> None:
    if new_parent_id is None:
        return
    if new_parent_id == unit.id:
        raise ValueError("Une unité ne peut pas être sa propre mère.")
    parent = db.get(Unit, new_parent_id)
    if parent is None:
        raise ValueError("Unité mère inexistante.")
    current = parent
    while current is not None:
        if current.id == unit.id:
            raise ValueError("Cette affectation créerait une boucle dans l'organigramme.")
        current = current.parent


def unit_strength(db: Session, unit_id: int) -> int:
    return db.scalar(select(func.count(Person.id)).where(
        Person.unit_id == unit_id, Person.status != "en_retraite")) or 0


def unit_strength_recursive(db: Session, unit: "Unit") -> int:
    total = unit_strength(db, unit.id)
    for child in unit.children:
        total += unit_strength_recursive(db, child)
    return total


def ensure_position_free(db: Session, position: Position) -> None:
    holder = db.scalar(select(Person).where(Person.position_id == position.id,
                                            Person.status != "en_retraite"))
    if holder is not None:
        raise ValueError(f"Le poste « {position.title} » est déjà occupé par "
                         f"{holder.first_name} {holder.last_name}.")


def appoint_person(db: Session, person: Person, position: Position, event_date: date,
                   replace_holder: bool = False) -> None:
    """Nomme un militaire à un poste ; vérifie le grade minimal recommandé."""
    rank = get_rank(person.rank_code)
    if rank.level < position.min_rank_level:
        raise ValueError(
            f"Nomination refusée : {rank.label(person.branch)} (niveau {rank.level}) "
            f"est inférieur au grade minimal requis « "
            f"{rank_label_min(position.min_rank_level)} » (niveau {position.min_rank_level}).")
    current_holder = db.scalar(select(Person).where(Person.position_id == position.id,
                                                    Person.status != "en_retraite"))
    if current_holder is not None and current_holder.id != person.id:
        if not replace_holder:
            raise ValueError("Le poste est déjà occupé. Utilisez le relevage de fonctions.")
        relieve_person(db, current_holder, event_date,
                       f"Remplacé par {person.first_name} {person.last_name}")
    if person.unit_id != position.unit_id:
        transfer_person(db, person, db.get(Unit, position.unit_id), None, event_date,
                        f"Affectation pour prise de fonction : {position.title}")
    person.position_id = position.id
    person.position_start_date = event_date
    position.start_date = event_date
    position.end_date = None
    if position.is_command:
        position.unit.commander_id = person.id
    unit = db.get(Unit, position.unit_id)
    add_event(db, person, event_date, "nomination",
              f"Nommé(e) {position.title} — {unit.name}")
    add_journal(db, event_date, "nomination",
                f"{get_rank(person.rank_code).label(person.branch)} {person.last_name} "
                f"{person.first_name} est nommé(e) {position.title} — {unit.name}.",
                person_id=person.id, unit_id=unit.id)


def relieve_person(db: Session, person: Person, event_date: date, reason: str = "") -> None:
    position = person.position
    if position is None:
        return
    unit = db.get(Unit, position.unit_id)
    if position.is_command and unit and unit.commander_id == person.id:
        unit.commander_id = None
    add_event(db, person, event_date, "relevage_fonction",
              f"Quitte ses fonctions de {position.title} — {unit.name}", reason)
    add_journal(db, event_date, "nomination",
                f"{get_rank(person.rank_code).label(person.branch)} {person.last_name} "
                f"{person.first_name} quitte ses fonctions de {position.title} — {unit.name}.",
                person_id=person.id, unit_id=unit.id)
    position.end_date = event_date
    person.position_id = None
    person.position_start_date = None


def rank_label_min(level: int) -> str:
    for r in RANKS:
        if r.level == level:
            return r.label("Terre")
    return f"niveau {level}"


# ---------------------------------------------------------------------------
# Promotions
# ---------------------------------------------------------------------------

def promotion_rules(db: Session) -> dict:
    settings = db.get(Settings, 1)
    return (settings.get("promotion_rules") if settings else None) or {
        "min_grade_seniority": dict(DEFAULT_GRADE_SENIORITY),
        "min_service_years": 1,
        "min_evaluation": 10,
        "require_training": False,
        "quotas_per_year": {"MR": 80, "SO": 25, "OS": 8, "OSUP": 4, "OG": 1},
    }


def evaluation_average(db: Session, person: Person) -> float | None:
    row = db.execute(select(func.avg(Evaluation.score)).where(Evaluation.person_id == person.id)).scalar()
    return round(row, 2) if row is not None else None


def has_required_training(db: Session, person: Person) -> bool:
    return db.scalar(select(func.count(TrainingEnrollment.id)).where(
        TrainingEnrollment.person_id == person.id,
        TrainingEnrollment.status == "termine")) > 0


def eligibility_report(db: Session, person: Person, game_date: date, rules: dict) -> dict:
    """Vérifie les conditions d'éligibilité à l'avancement."""
    blockers: list[str] = []
    target = next_rank(person.rank_code)
    if target is None:
        return {"eligible": False, "blockers": ["Grade suprême atteint"], "target": None}
    min_grade_years = rules.get("min_grade_seniority", {}).get(person.rank_code, 2)
    grade_years = (game_date - person.rank_date).days / 365.25
    service_years = (game_date - person.incorporation_date).days / 365.25
    if grade_years < min_grade_years:
        blockers.append(f"Ancienneté dans le grade insuffisante "
                        f"({grade_years:.1f} an(s) pour {min_grade_years} requis)")
    if service_years < rules.get("min_service_years", 1):
        blockers.append("Ancienneté de service insuffisante")
    avg = evaluation_average(db, person)
    min_eval = rules.get("min_evaluation", 10)
    if avg is None:
        if min_eval > 0:
            blockers.append("Aucune évaluation professionnelle enregistrée")
    elif avg < min_eval:
        blockers.append(f"Évaluation moyenne {avg}/20 inférieure au seuil ({min_eval}/20)")
    if rules.get("require_training") and not has_required_training(db, person):
        blockers.append("Aucune formation validée")
    quota_left = quota_remaining(db, person, game_date, rules)
    if quota_left <= 0:
        blockers.append("Quota d'avancement de la catégorie épuisé pour l'année")
    return {"eligible": len(blockers) == 0, "blockers": blockers, "target": target.code,
            "grade_years": round(grade_years, 2), "service_years": round(service_years, 2),
            "avg_evaluation": avg, "quota_remaining": quota_left}


def quota_remaining(db: Session, person: Person, game_date: date, rules: dict) -> int:
    """Postes restants dans le quota annuel de la catégorie du militaire."""
    category = get_rank(person.rank_code).category
    target = next_rank(person.rank_code)
    if target is None:
        return 0
    quotas = rules.get("quotas_per_year", {})
    # Le quota porte sur la catégorie d'origine du militaire promu.
    used = db.scalar(select(func.count(PromotionRequest.id)).where(
        PromotionRequest.status == "validee",
        func.strftime("%Y", PromotionRequest.decision_date) == str(game_date.year),
        PromotionRequest.from_rank.in_([r.code for r in RANKS if r.category == category])))
    total = int(quotas.get(category, 0))
    return max(0, total - (used or 0))


def apply_promotion(db: Session, person: Person, to_rank_code: str, event_date: date,
                    comment: str = "") -> None:
    """Effectue réellement la promotion : un seul grade à la fois, historique mis à jour."""
    from .ranks import rank_label
    old = get_rank(person.rank_code)
    new = get_rank(to_rank_code)
    if new.level != old.level + 1:
        raise ValueError("Une promotion ne peut sauter aucun grade intermédiaire.")
    person.rank_code = new.code
    person.rank_date = event_date
    add_event(db, person, event_date, "promotion",
              f"Promu(e) {new.label(person.branch)}",
              comment, {"from_rank": old.code, "to_rank": new.code})
    add_journal(db, event_date, "promotion",
                f"{old.label(person.branch)} {person.last_name} {person.first_name} "
                f"est promu(e) {new.label(person.branch)}.", person_id=person.id)


# ---------------------------------------------------------------------------
# Mutations
# ---------------------------------------------------------------------------

def transfer_person(db: Session, person: Person, to_unit: "Unit", new_position_id: int | None,
                    event_date: date, reason: str = "") -> None:
    from .models import Unit
    if to_unit.id == person.unit_id and new_position_id == person.position_id:
        return
    old_unit = person.unit
    if person.position is not None and person.position.unit_id != to_unit.id:
        relieve_person(db, person, event_date, "Mutation vers une autre unité")
    person.unit_id = to_unit.id
    if new_position_id is not None:
        position = db.get(Position, new_position_id)
        if position is None:
            raise ValueError("Poste de destination inexistant.")
        appoint_person(db, person, position, event_date, replace_holder=False)
    else:
        person.position_id = None
        person.position_start_date = None
    old_name = old_unit.name if old_unit else "hors unité"
    add_event(db, person, event_date, "mutation",
              f"Muté(e) : {old_name} → {to_unit.name}", reason)
    add_journal(db, event_date, "mutation",
                f"{get_rank(person.rank_code).label(person.branch)} {person.last_name} "
                f"{person.first_name} est muté(e) au {to_unit.name}.",
                person_id=person.id, unit_id=to_unit.id)


# ---------------------------------------------------------------------------
# Simulation temporelle
# ---------------------------------------------------------------------------

def get_simulation(db: Session) -> SimulationState:
    state = db.get(SimulationState, 1)
    if state is None:
        state = SimulationState(id=1, current_date=date(2026, 1, 1))
        db.add(state)
        db.flush()
    return state


def snapshot_effectifs(db: Session, game_date: date) -> None:
    exists = db.scalar(select(EffectifSnapshot.id).where(EffectifSnapshot.snap_date == game_date))
    if exists:
        return
    total = officiers = sous_off = mr = 0
    for person in db.scalars(select(Person).where(Person.status != "en_retraite",
                                                  Person.status != "en_attente")):
        total += 1
        cat = get_rank(person.rank_code).category
        if cat in ("OS", "OSUP", "OG"):
            officiers += 1
        elif cat == "SO":
            sous_off += 1
        else:
            mr += 1
    db.add(EffectifSnapshot(snap_date=game_date, total=total, officiers=officiers,
                            sous_officiers=sous_off, militaires_rang=mr))


def tick(db: Session, days: int) -> dict:
    """Avance la date du jeu jour par jour et applique les conséquences."""
    state = get_simulation(db)
    settings = db.get(Settings, 1)
    rules = promotion_rules(db)
    events: list[dict] = []
    start = state.current_date
    for offset in range(days):
        today = start + timedelta(days=offset + 1)
        state.current_date = today

        for request in db.scalars(select(PromotionRequest).where(
                PromotionRequest.status == "programmee",
                PromotionRequest.scheduled_date <= today)):
            person = db.get(Person, request.person_id)
            if person is None or person.status == "en_retraite":
                continue
            try:
                apply_promotion(db, person, request.to_rank, today, request.comment)
                request.status = "validee"
                request.decision_date = today
                events.append({"date": str(today), "type": "promotion",
                               "message": f"Promotion effective de {person.last_name} "
                                          f"({request.from_rank} → {request.to_rank})"})
            except ValueError as exc:
                request.status = "refusee"
                request.decision_date = today
                request.comment = f"{request.comment} | Refusée automatiquement : {exc}"

        for request in db.scalars(select(MutationRequest).where(
                MutationRequest.status == "programmee",
                MutationRequest.scheduled_date <= today)):
            person = db.get(Person, request.person_id)
            to_unit = db.get(Unit, request.to_unit_id)
            if person is None or to_unit is None or person.status == "en_retraite":
                continue
            try:
                transfer_person(db, person, to_unit, request.new_position_id, today,
                                request.reason)
                request.status = "executee"
                request.decision_date = today
                events.append({"date": str(today), "type": "mutation",
                               "message": f"Mutation effective de {person.last_name} "
                                          f"vers {to_unit.name}"})
            except ValueError as exc:
                request.status = "refusee"
                request.decision_date = today
                request.comment = f"{request.comment} | Échec : {exc}"

        for enrollment in db.scalars(select(TrainingEnrollment).where(
                TrainingEnrollment.status == "en_cours",
                TrainingEnrollment.end_date <= today)):
            enrollment.status = "termine"
            person = db.get(Person, enrollment.person_id)
            training = db.get(TrainingDef, enrollment.training_id)
            if person is not None:
                if person.status == "en_formation":
                    person.status = "en_activite"
                add_event(db, person, today, "formation",
                          f"Formation terminée : {training.name if training else enrollment.training_id}")
                add_journal(db, today, "formation",
                            f"{person.first_name} {person.last_name} termine la formation "
                            f"« {training.name if training else ''} ».", person_id=person.id)
                events.append({"date": str(today), "type": "formation",
                               "message": f"Fin de formation : {person.last_name}"})

        age_limit = ((settings.get("simulation") or {}).get("retirement_age", 62)
                     if settings is not None else 62)
        for person in db.scalars(select(Person).where(
                Person.status.in_(["en_activite", "en_formation", "en_mutation", "en_attente"]))):
            age = (today - person.birth_date).days / 365.25
            if age >= age_limit:
                if person.position is not None:
                    relieve_person(db, person, today, "Départ en retraite")
                person.status = "en_retraite"
                add_event(db, person, today, "retraite", "Départ en retraite")
                add_journal(db, today, "retraite",
                            f"{get_rank(person.rank_code).label(person.branch)} "
                            f"{person.last_name} {person.first_name} fait valoir ses droits "
                            f"à la retraite.", person_id=person.id)
                events.append({"date": str(today), "type": "retraite",
                               "message": f"Départ en retraite : {person.last_name}"})

        if today.day == 1 and settings is not None:
            monthly = (settings.get("simulation") or {}).get("monthly_recruits", 6)
            if monthly > 0:
                from .seed import create_candidates
                created = create_candidates(db, monthly, today)
                add_journal(db, today, "recrutement",
                            f"{created} nouvelle(s) recrue(s) se présentent en attente "
                            f"d'affectation.")
                events.append({"date": str(today), "type": "recrutement",
                               "message": f"{created} recrues disponibles"})

        if today.day == 1:
            snapshot_effectifs(db, today)

        if state.auto_promotion:
            run_auto_promotions(db, today, rules, events)

    snapshot_effectifs(db, state.current_date)
    db.commit()
    return {"current_date": state.current_date.isoformat(), "days": days, "events": events}


def run_auto_promotions(db: Session, today: date, rules: dict, events: list) -> None:
    """Avancement automatique — uniquement si la règle est explicitement activée."""
    for person in db.scalars(select(Person).where(Person.status == "en_activite",
                                                  Person.position_id.isnot(None))):
        report = eligibility_report(db, person, today, rules)
        if report["eligible"] and report["target"]:
            apply_promotion(db, person, report["target"], today, "Avancement automatique (règle activée)")
            events.append({"date": str(today), "type": "promotion",
                           "message": f"Avancement automatique : {person.last_name} → "
                                      f"{report['target']}"})
            break


def default_settings() -> dict:
    return {
        "promotion_rules": {
            "min_grade_seniority": dict(DEFAULT_GRADE_SENIORITY),
            "min_service_years": 1,
            "min_evaluation": 10,
            "require_training": False,
            "quotas_per_year": {"MR": 80, "SO": 25, "OS": 8, "OSUP": 4, "OG": 1},
        },
        "simulation": {
            "retirement_age": 62,
            "monthly_recruits": 6,
        },
    }
