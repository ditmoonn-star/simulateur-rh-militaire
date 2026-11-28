"""Génération des données initiales : 500 militaires fictifs, organigramme,
postes de commandement, évaluations, formations, dossiers et demandes en cours.

Tous les noms, matricules et parcours sont fictifs.
"""

from __future__ import annotations

import random
from datetime import date, timedelta

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from .models import (CareerEvent, Evaluation, JournalEntry, MutationRequest,
                     Person, Position, PromotionRequest, Settings,
                     SimulationState, TrainingDef, TrainingEnrollment, Unit)
from .ranks import DEFAULT_GRADE_SENIORITY, RANKS_BY_CODE, get_rank, next_rank
from .services import default_settings, snapshot_effectifs

FIRST_NAMES = [
    "Alexandre", "Camille", "Julien", "Marie", "Nicolas", "Sophie", "Thomas", "Claire",
    "Antoine", "Élise", "Maxime", "Charlotte", "Lucas", "Manon", "Hugo", "Léa",
    "Paul", "Justine", "Bastien", "Chloé", "Romain", "Anaïs", "Victor", "Sarah",
    "Théo", "Alice", "Gabriel", "Inès", "Arthur", "Julie", "Clément", "Laura",
    "Rémi", "Céline", "Damien", "Mélanie", "Florent", "Aurélie", "Vincent", "Émilie",
    "Yann", "Océane", "Quentin", "Margaux", "Adrien", "Salomé", "Étienne", "Noémie",
    "Mathieu", "Coralie", "Benjamin", "Amandine", "Sébastien", "Pauline", "Grégoire", "Estelle",
]
LAST_NAMES = [
    "Martin", "Bernard", "Durand", "Petit", "Moreau", "Laurent", "Lefebvre", "Roux",
    "Fournier", "Girard", "Bonnet", "Fontaine", "Chevalier", "Lambert", "Guerin", "Morel",
    "Garnier", "Faure", "Blanc", "Deschamps", "Perrin", "Morin", "Marchand", "Aubert",
    "Leclerc", "Renaud", "Colin", "Vidal", "Bourgeois", "Renault", "Muller", "Henry",
    "Roussel", "Nicolas", "Perrault", "Mathieu", "Clement", "Gauthier", "Dumont", "Lopez",
    "Monnier", "Richard", "Duval", "Leroy", "Prévost", "Blanchard", "Gallet", "Carpentier",
    "Lebrun", "Berger", "Mercier", "Dupuis", "Renard", "Denis", "Marchal", "Aubry",
]

SPECIALTIES = {
    "Terre": ["Infanterie", "Blindés Cavalerie", "Artillerie", "Génie", "Transmissions",
              "Logistique", "Train", "Renseignement"],
    "Marine": ["Navigation", "Guerre électronique", "Mécanique navale", "Fusiliers marins"],
    "Air": ["Maintenance aéronautique", "Contrôle aérien", "Sécurité incendie", "Commandos de l'Air"],
    "Gendarmerie": ["Ordre public", "Investigation", "Maintien de la paix"],
    "Service de santé": ["Médecine", "Soins infirmiers", "Pharmacie"],
    "SGA": ["Administration", "Ressources humaines", "Finance"],
}

REGIMENTS = [
    ("1er Régiment d'Infanterie", "Terre", "Infanterie", "Bitche"),
    ("2e Régiment du Génie", "Terre", "Génie", "Metz"),
    ("3e Régiment d'Artillerie de Marine", "Terre", "Artillerie", "Canjuers"),
    ("Escadron de Transport 1/62 « Vosges »", "Air", "Commandos de l'Air", "Evreux"),
    ("Flottille de Fusiliers 1re « Rhône »", "Marine", "Fusiliers marins", "Toulon"),
]

STAFF_POSITIONS = [
    ("Chef d'état-major", 19, True),
    ("Officier général adjoint", 17, True),
    ("Responsable du bureau Ressources Humaines", 14, False),
    ("Responsable du bureau Planification", 15, False),
    ("Officier traitement des effectifs", 13, False),
    ("Adjoint RH", 10, False),
]


def _pick_name(rng: random.Random, used: set[str]) -> tuple[str, str]:
    for _ in range(200):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        if f"{first}|{last}" not in used:
            used.add(f"{first}|{last}")
            return first, last
    return first + rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ", ), last


def _matricule(rng: random.Random, used: set[str]) -> str:
    while True:
        m = f"{rng.randint(1, 9)}{rng.randint(0, 9)}{rng.randint(1000, 9999)}{rng.choice('ABCDEFGH')}"
        if m not in used:
            used.add(m)
            return m


def init_settings(db: Session) -> None:
    if db.get(Settings, 1) is None:
        db.add(Settings(id=1, data=default_settings()))
    if db.get(SimulationState, 1) is None:
        db.add(SimulationState(id=1, current_date=date(2026, 1, 1), paused=True))


def create_units(db: Session) -> Unit:
    em = Unit(name="État-major d'organisation", unit_type="etat_major",
              theoretical_strength=12, garrison="Paris")
    db.add(em)
    db.flush()
    for title, min_level, is_cmd in STAFF_POSITIONS:
        db.add(Position(title=f"{title} (État-major)", unit_id=em.id,
                        min_rank_level=min_level, is_command=is_cmd))
    created: list[Unit] = []
    for reg_name, branch, spec, garrison in REGIMENTS:
        reg = Unit(name=reg_name, unit_type="regiment", parent_id=em.id,
                   theoretical_strength=rng_strength(900, 1100), garrison=garrison)
        db.add(reg)
        db.flush()
        created.append(reg)
        for bn_idx in (1, 2):
            bn = Unit(name=f"{bn_idx}er Bataillon" if bn_idx == 1 else f"{bn_idx}e Bataillon",
                      unit_type="bataillon", parent_id=reg.id,
                      theoretical_strength=rng_strength(320, 420), garrison=garrison)
            db.add(bn)
            db.flush()
            created.append(bn)
            for co_idx in (1, 2, 3):
                co = Unit(name=f"{co_idx}re Compagnie" if co_idx == 1 else f"{co_idx}e Compagnie",
                          unit_type="compagnie", parent_id=bn.id,
                          theoretical_strength=rng_strength(90, 130), garrison=garrison)
                db.add(co)
                db.flush()
                created.append(co)
                for sec_idx in (1, 2):
                    sec = Unit(name=f"{sec_idx}re Section" if sec_idx == 1 else f"{sec_idx}e Section",
                               unit_type="section", parent_id=co.id,
                               theoretical_strength=rng_strength(25, 35), garrison=garrison)
                    db.add(sec)
                    db.flush()
                    created.append(sec)
                    for gr_idx in (1, 2):
                        grp = Unit(name=f"Groupe {gr_idx}",
                                   unit_type="groupe", parent_id=sec.id,
                                   theoretical_strength=rng_strength(8, 12), garrison=garrison)
                        db.add(grp)
                        db.flush()
                        created.append(grp)
    return em


def rng_strength(low: int, high: int) -> int:
    return random.randint(low, high)


SECTION_TITLES = [
    ("Chef de section", 8, True),
    ("Commandant de compagnie", 14, True),
    ("Commandant de bataillon", 14, True),
    ("Chef de corps", 17, True),
    ("Commandant en second", 13, True),
    ("Adjoint opérationnel", 10, False),
    ("Sergent instruteur", 6, False),
]


def create_command_positions(db: Session) -> None:
    units = db.scalars(select(Unit)).all()
    for unit in units:
        if unit.unit_type == "etat_major":
            continue
        title, min_level, is_cmd = {
            "regiment": ("Chef de corps", 17, True),
            "bataillon": ("Commandant de bataillon", 14, True),
            "compagnie": ("Commandant de compagnie", 14, True),
            "section": ("Chef de section", 8, True),
            "groupe": ("Chef de groupe", 6, True),
        }[unit.unit_type]
        db.add(Position(title=title, unit_id=unit.id, min_rank_level=min_level,
                        is_command=is_cmd))


def _rank_for_target(target: str) -> str:
    return target


def seed_person(db: Session, rng: random.Random, used_mat: set[str], used_names: set[str],
                game_date: date, rank_code: str, branch: str, specialty: str,
                status: str = "en_activite") -> Person:
    first, last = _pick_name(rng, used_names)
    age_years = rng.randint(19, 30) if get_rank(rank_code).category == "MR" else rng.randint(24, 58)
    if get_rank(rank_code).category == "OG":
        age_years = rng.randint(52, 60)
    birth = date(game_date.year - age_years, rng.randint(1, 12), rng.randint(1, 28))
    service_years = max(1, age_years - rng.randint(18, 22))
    inc = game_date - timedelta(days=int(service_years * 365.25))
    if inc > game_date - timedelta(days=200):
        inc = game_date - timedelta(days=rng.randint(200, 800))
    rank_years = DEFAULT_GRADE_SENIORITY.get(rank_code, 2) * rng.uniform(0.5, 1.4)
    rank_date = max(inc, game_date - timedelta(days=int(rank_years * 365.25)))
    person = Person(
        matricule=_matricule(rng, used_mat), first_name=first, last_name=last,
        birth_date=birth, incorporation_date=inc, branch=branch, specialty=specialty,
        status=status, rank_code=rank_code, rank_date=rank_date,
        email=f"{first.lower()}.{last.lower()}@armee.example.fr",
        phone=f"06 {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.randint(10, 99)}",
    )
    db.add(person)
    db.flush()
    db.add(CareerEvent(person_id=person.id, event_date=inc, event_type="incorporation",
                       title=f"Incorporation dans l'armée ({branch})",
                       description=f"Spécialité : {specialty}"))
    # Promotions passées cohérentes
    chain = []
    r = RANKS_BY_CODE["soldat"]
    target_level = get_rank(rank_code).level
    while r and r.level < target_level:
        chain.append(r.code)
        r = next_rank(r.code)
    prev_date = inc
    for code in chain[1:]:
        when = prev_date + timedelta(days=int(rng.randint(500, 1400)))
        if when >= rank_date:
            break
        db.add(CareerEvent(person_id=person.id, event_date=when, event_type="promotion",
                           title=f"Promu(e) {get_rank(code).label(branch)}",
                           extra={"from_rank": chain[chain.index(code) - 1], "to_rank": code}))
        prev_date = when
    # Évaluations
    for _ in range(rng.randint(1, 3)):
        when = game_date - timedelta(days=rng.randint(30, 1100))
        if when < inc:
            continue
        db.add(Evaluation(person_id=person.id, eval_date=when,
                          score=round(rng.uniform(9, 19), 1),
                          evaluator="Chef hiérarchique direct",
                          comment=rng.choice([
                              "Sérieux et exemplaire dans l'exécution des missions.",
                              "Bon sens administratif, à confirmer sur le terrain.",
                              "Excellent encadrement des subordonnés.",
                              "Compétences techniques solides, progression régulière.",
                              "Doit renforcer sa rigueur documentaire.",
                          ])))
    # Décorations fictives
    if rng.random() < 0.15:
        when = game_date - timedelta(days=rng.randint(100, 1500))
        db.add(CareerEvent(person_id=person.id, event_date=when, event_type="decoration",
                           title=rng.choice([
                               "Médaille de la Défense nationale (étoile de bronze)",
                               "Témoignage officiel de satisfaction",
                               "Médaille d'outre-mer (agrafe fictive)",
                               "Citation à l'ordre du régiment",
                           ])))
    # Formation suivie
    if rng.random() < 0.35:
        when = game_date - timedelta(days=rng.randint(60, 1200))
        db.add(CareerEvent(person_id=person.id, event_date=when, event_type="formation",
                           title="Stage de spécialité suivi",
                           description=rng.choice([
                               "Brevet de spécialiste", "Stage de commandement d'unité",
                               "Formation gestion administrative RH",
                               "Stage maintenance équipements",
                           ])))
    return person


def seed_all(db: Session, total: int = 500) -> None:
    """Génère l'intégralité des données initiales."""
    rng = random.Random(20260101)
    game_date = date(2026, 1, 1)
    init_settings(db)
    snapshot_effectifs(db, game_date)

    used_mat: set[str] = set()
    used_names: set[str] = set()

    em = create_units(db)
    create_command_positions(db)
    db.flush()

    units = db.scalars(select(Unit)).all()
    staff_positions = [p for p in db.scalars(select(Position)).all()
                       if p.unit_id == em.id]
    cmd_positions: dict[str, list[Position]] = {}
    for p in db.scalars(select(Position)).all():
        if p.unit_id != em.id:
            unit = db.get(Unit, p.unit_id)
            cmd_positions.setdefault(unit.unit_type, []).append(p)
    for key in cmd_positions:
        rng.shuffle(cmd_positions[key])

    # Pyramide des grades : total ~500
    plan = [
        ("general_division", 1), ("general_brigade", 2),
        ("colonel", 4), ("lieutenant_colonel", 5), ("commandant", 7),
        ("capitaine", 14), ("lieutenant", 12), ("sous_lieutenant", 8),
        ("aspirant", 5),
        ("major", 6), ("adjudant_chef", 14), ("adjudant", 26),
        ("sergent_chef", 34), ("sergent", 60),
        ("caporal_chef", 55), ("caporal", 70),
        ("soldat_1cl", 80), ("soldat", 100),
    ]
    plan_total = sum(n for _, n in plan)
    adjust = total - plan_total
    if adjust != 0:
        last_rank, last_n = plan[-1]
        plan[-1] = (last_rank, max(1, last_n + adjust))

    persons: list[Person] = []
    all_units_by_type: dict[str, list[Unit]] = {}
    for unit in units:
        all_units_by_type.setdefault(unit.unit_type, []).append(unit)

    for rank_code, count in plan:
        rank = get_rank(rank_code)
        for _ in range(count):
            branch = "Terre"
            specialty = "Infanterie"
            if rank.category in ("OS", "OSUP", "OG"):
                branch = rng.choice(["Terre", "Terre", "Terre", "Air", "Marine", "Service de santé"])
            else:
                reg = rng.choice(REGIMENTS)
                branch = reg[1]
                specialty = rng.choice(SPECIALTIES[branch])
            status = "en_activite"
            roll = rng.random()
            if roll < 0.02:
                status = "en_formation"
            elif roll < 0.025:
                status = "en_disponibilite"
            elif roll < 0.03:
                status = "en_mutation"
            person = seed_person(db, rng, used_mat, used_names, game_date,
                                 rank_code, branch, specialty, status)
            persons.append(person)

    # Affectation aux unités
    officers = [p for p in persons if get_rank(p.rank_code).category in ("OS", "OSUP", "OG")]
    sous_officiers = [p for p in persons if get_rank(p.rank_code).category == "SO"]
    mr_list = [p for p in persons if get_rank(p.rank_code).category == "MR"]

    def by_level(pool: list[Person], code: str) -> list[Person]:
        return sorted([p for p in pool if p.rank_code == code],
                      key=lambda p: p.rank_date)

    # État-major
    staff_fill = [
        ("Chef d'état-major (État-major)", "general_division"),
        ("Officier général adjoint (État-major)", "general_brigade"),
        ("Responsable du bureau Planification (État-major)", "colonel"),
        ("Responsable du bureau Ressources Humaines (État-major)", "commandant"),
        ("Officier traitement des effectifs (État-major)", "capitaine"),
    ]
    pool_off = list(officers)
    for title, rank_code in staff_fill:
        position = next((p for p in staff_positions if p.title == title), None)
        if position is None:
            continue
        candidates = [p for p in pool_off if p.rank_code == rank_code]
        if not candidates:
            candidates = [p for p in pool_off
                          if get_rank(p.rank_code).level >= position.min_rank_level]
        if candidates:
            person = candidates[0]
            _assign(db, person, position, game_date)
            pool_off.remove(person)

    # Commandements de régiments / bataillons / compagnies / sections
    regiment_cmds = cmd_positions.get("regiment", [])
    for position in regiment_cmds:
        pool = [p for p in pool_off if p.rank_code in ("colonel", "lieutenant_colonel")]
        if pool:
            _assign(db, pool[0], position, game_date)
            pool_off.remove(pool[0])
    for position in cmd_positions.get("bataillon", []):
        pool = [p for p in pool_off if p.rank_code in ("commandant", "capitaine")]
        if pool:
            _assign(db, pool[0], position, game_date)
            pool_off.remove(pool[0])
    for position in cmd_positions.get("compagnie", []):
        pool = [p for p in pool_off if p.rank_code in ("capitaine", "lieutenant")]
        if pool:
            _assign(db, pool[0], position, game_date)
            pool_off.remove(pool[0])
    # Quelques postes de commandant en second occupés, d'autres vacants
    second_positions = db.scalars(select(Position).where(Position.title == "Commandant en second")).all()
    for position in second_positions[:2]:
        pool = [p for p in pool_off if get_rank(p.rank_code).level >= 13]
        if pool:
            _assign(db, pool[0], position, game_date)
            pool_off.remove(pool[0])
    # Chefs de section (sous-officiers supérieurs), certains vacants
    section_cmds = cmd_positions.get("section", [])
    so_pool = sorted([p for p in sous_officiers
                      if get_rank(p.rank_code).level >= 7],
                     key=lambda p: p.rank_date)
    filled = 0
    for position in section_cmds:
        if filled < len(so_pool) * 0.75 and so_pool:
            _assign(db, so_pool[0], position, game_date)
            sous_officiers.remove(so_pool[0])
            so_pool.pop(0)
            filled += 1

    # Répartition du reste : sous-officiers dans compagnies/sections, MR dans sections/groupes
    line_units = [u for u in units if u.unit_type in ("compagnie", "section", "groupe")]
    for i, person in enumerate(sous_officiers):
        _move(db, person, line_units[i % len(line_units)], game_date)
    for i, person in enumerate(mr_list):
        _move(db, person, line_units[i % len(line_units)], game_date)
    for i, person in enumerate(pool_off):
        non_cmd = [u for u in units if u.unit_type in ("regiment", "bataillon")]
        _move(db, person, non_cmd[i % len(non_cmd)], game_date)

    # Demandes de promotion en attente (cohérentes)
    active = [p for p in persons if p.status == "en_activite" and p.unit_id]
    rng.shuffle(active)
    count_requests = 0
    for person in active:
        target = next_rank(person.rank_code)
        if target is None or count_requests >= 8:
            break
        if get_rank(person.rank_code).category == "OG":
            continue
        db.add(PromotionRequest(person_id=person.id, from_rank=person.rank_code,
                                to_rank=target.code, request_date=game_date,
                                status="proposee", comment="Proposition du chef de corps"))
        count_requests += 1

    # Mutations en attente
    mutation_candidates = [p for p in persons if p.status == "en_mutation"]
    mutation_candidates += rng.sample([p for p in persons
                                       if p.status == "en_activite" and p.unit_id], 4)
    for person in mutation_candidates[:6]:
        to_unit = rng.choice(line_units)
        db.add(MutationRequest(person_id=person.id, from_unit_id=person.unit_id,
                               to_unit_id=to_unit.id, request_date=game_date,
                               status="en_attente",
                               reason=rng.choice(["Rapprochement familial",
                                                  "Besoin de service",
                                                  "Choix du militaire"])))

    # Définitions de formations fictives
    trainings = [
        ("Stage initial du combattant", "Infanterie", 60),
        ("Brevet de chef de groupe", "Infanterie", 90),
        ("Cours de qualification sous-officier", "Transversal", 120),
        ("Stage d'adaptation à l'encadrement", "Transversal", 45),
        ("Formation maintenance équipements au combat", "Génie", 75),
        ("Stage gestion administrative RH", "Administration", 40),
        ("Brevet militaire de parachutiste", "Infanterie", 30),
        ("Stage officier traitement des effectifs", "Administration", 55),
    ]
    training_defs = []
    for name, spec, days in trainings:
        tdef = TrainingDef(name=name, specialty=spec, duration_days=days,
                           description=f"Formation fictive de {days} jours — {spec}.")
        db.add(tdef)
        training_defs.append(tdef)
    db.flush()
    # Militaires actuellement en formation
    for person in [p for p in persons if p.status == "en_formation"][:12]:
        tdef = rng.choice(training_defs)
        start = game_date - timedelta(days=rng.randint(5, tdef.duration_days - 5))
        db.add(TrainingEnrollment(person_id=person.id, training_id=tdef.id,
                                  start_date=start,
                                  end_date=start + timedelta(days=tdef.duration_days),
                                  status="en_cours"))
    # Formations terminées dans les dossiers
    for person in rng.sample(persons, 60):
        tdef = rng.choice(training_defs)
        end = game_date - timedelta(days=rng.randint(60, 900))
        db.add(TrainingEnrollment(person_id=person.id, training_id=tdef.id,
                                  start_date=end - timedelta(days=tdef.duration_days),
                                  end_date=end, status="termine"))
        db.add(CareerEvent(person_id=person.id, event_date=end, event_type="formation",
                           title=f"Formation validée : {tdef.name}"))

    db.add(JournalEntry(entry_date=game_date, category="système",
                        message="Initialisation de la base : 500 dossiers militaires, "
                                "organigramme et postes de commandement générés."))
    db.commit()


def _assign(db: Session, person: Person, position: Position, event_date: date) -> None:
    person.unit_id = position.unit_id
    person.position_id = position.id
    person.position_start_date = event_date
    position.start_date = event_date
    if position.is_command:
        unit = db.get(Unit, position.unit_id)
        unit.commander_id = person.id


def _move(db: Session, person: Person, unit: Unit, event_date: date) -> None:
    person.unit_id = unit.id


def create_candidates(db: Session, count: int, game_date: date) -> int:
    """Génère de nouvelles recrues en attente d'affectation (candidats)."""
    rng = random.Random()
    used_mat = set(db.scalars(select(Person.matricule)).all())
    used_names = set()
    for first, last in db.execute(select(Person.first_name, Person.last_name)).all():
        used_names.add(f"{first}|{last}")
    created = 0
    for _ in range(count):
        seed_person(db, rng, used_mat, used_names, game_date, "soldat",
                    rng.choice(["Terre", "Terre", "Air", "Marine"]),
                    rng.choice(SPECIALTIES["Terre"]), status="en_attente")
        created += 1
    db.flush()
    return created
