"""Tests des opérations critiques : promotions, mutations, postes, persistance."""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select

from app.database import SessionLocal, engine
from app.models import (CareerEvent, Evaluation, Person, Position, Unit)
from app.services import tick

from conftest import advance_days


def _pick(db, **filters):
    query = select(Person)
    for key, value in filters.items():
        query = query.where(getattr(Person, key) == value)
    return db.scalars(query.limit(1)).first()


def _make_eligible(person: Person, game_date: date, db):
    """Force l'éligibilité : ancienneté dans le grade + évaluations correctes."""
    from app.ranks import DEFAULT_GRADE_SENIORITY
    required = DEFAULT_GRADE_SENIORITY.get(person.rank_code, 2) + 2
    person.rank_date = game_date - timedelta(days=int(required * 365.25))
    person.incorporation_date = min(person.incorporation_date,
                                    game_date - timedelta(days=int((required + 3) * 365.25)))
    db.add(Evaluation(person_id=person.id, eval_date=game_date - timedelta(days=30),
                      score=16.0, evaluator="Test", comment="Test"))
    db.commit()


def _game_date(db):
    from app.services import get_simulation
    return get_simulation(db).current_date


def test_seed_created_persons(client, db_session):
    count = len(db_session.scalars(select(Person)).all())
    assert count >= 120
    matricules = {p.matricule for p in db_session.scalars(select(Person)).all()}
    assert len(matricules) == count, "Matricules non uniques"


def test_persistence_across_restart(client, db_session):
    db = SessionLocal()
    total_before = db.scalar(select(__import__("sqlalchemy").func.count(Person.id)))
    db.close()
    engine.dispose()
    from app.database import SessionLocal as SL2, engine as engine2
    db2 = SL2()
    total_after = db2.scalar(select(__import__("sqlalchemy").func.count(Person.id)))
    db2.close()
    assert total_before == total_after


def test_promotion_updates_grade_and_history(client, db_session):
    db = SessionLocal()
    person = _pick(db, status="en_activite")
    from app.ranks import get_rank, next_rank
    target = next_rank(person.rank_code)
    game_date = _game_date(db)
    _make_eligible(person, game_date, db)

    response = client.post("/api/promotions", json={"person_id": person.id,
                                                    "comment": "Test"})
    assert response.status_code == 201, response.text
    request_id = response.json()["id"]
    decision = client.post(f"/api/promotions/{request_id}/decision",
                           json={"decision": "validee", "comment": "Approuvé"})
    assert decision.status_code == 200, decision.text

    db.refresh(person)
    assert person.rank_code == target.code, "Le grade n'a pas été réellement modifié"
    assert person.rank_date == game_date
    events = db.scalars(select(CareerEvent).where(
        CareerEvent.person_id == person.id, CareerEvent.event_type == "promotion")).all()
    assert any(e.title for e in events), "Promotion absente de l'historique"
    assert person.rank_date is not None
    db.close()


def test_promotion_refused_when_ineligible(client, db_session):
    db = SessionLocal()
    person = _pick(db, status="en_activite")
    person.rank_date = _game_date(db)  # vient d'être promu : non éligible
    db.commit()
    person_id = person.id
    db.close()

    response = client.post("/api/promotions", json={"person_id": person_id})
    assert response.status_code == 201
    request_id = response.json()["id"]
    decision = client.post(f"/api/promotions/{request_id}/decision",
                           json={"decision": "validee"})
    assert decision.status_code == 422, "Une promotion inéligible a été acceptée"


def test_mutation_updates_assignment_and_history(client, db_session):
    db = SessionLocal()
    person = _pick(db, status="en_activite")
    person_id = person.id
    old_unit = person.unit_id
    target_unit = db.scalars(select(Unit).where(Unit.id != old_unit).limit(1)).first()
    db.close()

    response = client.post("/api/mutations", json={
        "person_ids": [person_id], "to_unit_id": target_unit.id,
        "reason": "Test mutation"})
    assert response.status_code == 201, response.text
    request_id = response.json()[0]["id"]
    decision = client.post(f"/api/mutations/{request_id}/decision",
                           json={"decision": "validee"})
    assert decision.status_code == 200, decision.text

    db = SessionLocal()
    person = db.get(Person, person_id)
    assert person.unit_id == target_unit.id, "L'affectation n'a pas été mise à jour"
    events = db.scalars(select(CareerEvent).where(
        CareerEvent.person_id == person_id, CareerEvent.event_type == "mutation")).all()
    assert events, "Mutation absente de l'historique"
    db.close()


def test_position_cannot_have_two_holders(client, db_session):
    from app.ranks import get_rank
    db = SessionLocal()
    position = db.scalars(select(Position).where(Position.min_rank_level <= 6)).first()
    level = position.min_rank_level
    people = [p for p in db.scalars(select(Person).where(
        Person.status == "en_activite")).all()
        if get_rank(p.rank_code).level >= level][:2]
    a, b = people
    position_id = position.id
    a_id, b_id = a.id, b.id
    db.close()

    first = client.post(f"/api/positions/{position_id}/appoint",
                        json={"person_id": a_id})
    assert first.status_code in (200, 201), first.text
    second = client.post(f"/api/positions/{position_id}/appoint",
                         json={"person_id": b_id})
    assert second.status_code >= 400, "Deux titulaires pour un même poste"
    replace = client.post(f"/api/positions/{position_id}/appoint?replace=true",
                          json={"person_id": b_id})
    assert replace.status_code == 200, replace.text


def test_appointment_requires_minimal_rank(client, db_session):
    db = SessionLocal()
    position = db.scalars(select(Position).where(Position.min_rank_level >= 14)).first()
    junior = db.scalars(select(Person).where(
        Person.rank_code == "soldat", Person.status == "en_activite")).first()
    position_id, junior_id = position.id, junior.id
    db.close()

    response = client.post(f"/api/positions/{position_id}/appoint",
                           json={"person_id": junior_id})
    assert response.status_code == 422, "Un soldat a été nommé à un poste d'officier supérieur"


def test_no_hierarchy_loop(client):
    response = client.post("/api/units", json={
        "name": "Unité test", "unit_type": "compagnie", "parent_id": None})
    assert response.status_code == 201
    unit_id = response.json()["id"]
    loop = client.put(f"/api/units/{unit_id}", json={"parent_id": unit_id})
    assert loop.status_code == 422, "Une unité peut être sa propre mère"


def test_single_grade_per_person(client, db_session):
    """Un militaire ne possède qu'un seul grade : champ unique vérifié."""
    db = SessionLocal()
    person = _pick(db, status="en_activite")
    assert person.rank_date is not None
    from app.ranks import RANKS_BY_CODE
    assert person.rank_code in RANKS_BY_CODE
    db.close()


def test_simulation_tick_moves_date_and_executes_scheduled(client, db_session):
    db = SessionLocal()
    from app.models import PromotionRequest as PR
    busy = set(db.scalars(select(PR.person_id).where(
        PR.status.in_(["proposee", "programmee"]))).all())
    person = db.scalars(select(Person).where(
        Person.status == "en_activite",
        Person.id.not_in(busy) if busy else True)).first()
    assert person is not None
    from app.ranks import next_rank
    target = next_rank(person.rank_code)
    game_date = _game_date(db)
    _make_eligible(person, game_date, db)
    scheduled = game_date + timedelta(days=10)
    response = client.post("/api/promotions", json={
        "person_id": person.id, "scheduled_date": scheduled.isoformat()})
    assert response.status_code == 201
    person_id = person.id
    db.close()

    result = advance_days(12)
    assert result["events"], "Aucun événement produit par le passage du temps"

    db = SessionLocal()
    person = db.get(Person, person_id)
    assert person.rank_code == target.code, "La promotion programmée ne s'est pas exécutée"
    db.close()


def test_retirement_and_position_release(client, db_session):
    db = SessionLocal()
    person = db.scalars(select(Person).where(
        Person.status == "en_activite", Person.position_id.isnot(None))).first()
    person_id = person.id
    person.birth_date = _game_date(db) - timedelta(days=int(70 * 365.25))
    db.commit()
    db.close()

    advance_days(1)

    db = SessionLocal()
    person = db.get(Person, person_id)
    assert person.status == "en_retraite", "Le départ en retraite n'a pas été appliqué"
    assert person.position_id is None, "Le poste n'a pas été libéré au départ en retraite"
    db.close()


def test_backup_restore_roundtrip(client):
    export_before = client.get("/api/backup/all.json").json()
    created = client.post("/api/backup/create").json()
    assert "created" in created
    backups = client.get("/api/backup/list").json()
    assert backups
    name = backups[0]
    restored = client.post(f"/api/backup/restore/{name}").json()
    assert restored["restored"] == name
    export_after = client.get("/api/backup/all.json").json()
    assert len(export_after["tables"]["persons"]) == len(export_before["tables"]["persons"])


def test_candidates_generation_and_incorporation(client):
    generated = client.post("/api/recruitment/generate?count=3").json()
    assert generated["created"] == 3
    candidates = client.get("/api/recruitment/candidates").json()
    assert len(candidates) >= 3
    units = client.get("/api/units").json()
    unit_id = units[0]["id"]
    trainings = client.get("/api/recruitment/trainings").json()
    candidate = candidates[0]
    response = client.post("/api/recruitment/incorporate", json={
        "candidate_id": candidate["id"], "unit_id": unit_id,
        "rank_code": "soldat", "incorporation_date": "2026-01-05",
        "training_id": trainings[0]["id"] if trainings else None})
    assert response.status_code == 200, response.text
