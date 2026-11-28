"""Référentiel des grades de l'Armée française contemporaine.

Un grade est défini par :
- un code technique unique,
- une catégorie hiérarchique (MR, SO, OS, OSUP, OG),
- un niveau numérique croissant (servant aux comparaisons),
- les libellés officiels selon l'armée (Terre, Marine, Air et Espace, Gendarmerie),
- des exigences d'avancement par défaut.
"""

from dataclasses import dataclass, field

CATEGORIES = {
    "MR": "Militaire du rang",
    "SO": "Sous-officier",
    "OS": "Officier subalterne",
    "OSUP": "Officier supérieur",
    "OG": "Officier général",
}

BRANCHES = ["Terre", "Marine", "Air", "Gendarmerie", "Service de santé", "SGA"]


@dataclass(frozen=True)
class Rank:
    code: str
    category: str
    level: int
    labels: dict = field(default_factory=dict)

    def label(self, branch: str = "Terre") -> str:
        return self.labels.get(branch) or self.labels["Terre"]


RANKS: list[Rank] = [
    Rank("soldat", "MR", 1, {"Terre": "Soldat", "Marine": "Matelot", "Air": "Soldat", "Gendarmerie": "Gendarme adjoint volontaire"}),
    Rank("soldat_1cl", "MR", 2, {"Terre": "Soldat de première classe", "Marine": "Matelot breveté", "Air": "Soldat de première classe"}),
    Rank("caporal", "MR", 3, {"Terre": "Caporal", "Marine": "Second quartier-maître", "Air": "Caporal"}),
    Rank("caporal_chef", "MR", 4, {"Terre": "Caporal-chef", "Marine": "Quartier-maître", "Air": "Caporal-chef"}),
    Rank("caporal_chef_1cl", "MR", 5, {"Terre": "Caporal-chef de première classe", "Air": "Caporal-chef de première classe"}),
    Rank("sergent", "SO", 6, {"Terre": "Sergent", "Marine": "Second maître", "Air": "Sergent", "Gendarmerie": "Maréchal des logis"}),
    Rank("sergent_chef", "SO", 7, {"Terre": "Sergent-chef", "Marine": "Maître", "Air": "Sergent-chef", "Gendarmerie": "Maréchal des logis-chef"}),
    Rank("adjudant", "SO", 8, {"Terre": "Adjudant", "Marine": "Premier maître", "Air": "Adjudant", "Gendarmerie": "Adjudant"}),
    Rank("adjudant_chef", "SO", 9, {"Terre": "Adjudant-chef", "Marine": "Premier maître principal", "Air": "Adjudant-chef"}),
    Rank("major", "SO", 10, {"Terre": "Major", "Marine": "Major", "Air": "Major"}),
    Rank("aspirant", "OS", 11, {"Terre": "Aspirant", "Marine": "Aspirant", "Air": "Aspirant"}),
    Rank("sous_lieutenant", "OS", 12, {"Terre": "Sous-lieutenant", "Marine": "Enseigne de vaisseau de 2e classe", "Air": "Sous-lieutenant"}),
    Rank("lieutenant", "OS", 13, {"Terre": "Lieutenant", "Marine": "Enseigne de vaisseau de 1re classe", "Air": "Lieutenant"}),
    Rank("capitaine", "OS", 14, {"Terre": "Capitaine", "Marine": "Lieutenant de vaisseau", "Air": "Capitaine"}),
    Rank("commandant", "OSUP", 15, {"Terre": "Commandant", "Marine": "Capitaine de corvette", "Air": "Commandant"}),
    Rank("lieutenant_colonel", "OSUP", 16, {"Terre": "Lieutenant-colonel", "Marine": "Capitaine de frégate", "Air": "Lieutenant-colonel"}),
    Rank("colonel", "OSUP", 17, {"Terre": "Colonel", "Marine": "Capitaine de vaisseau", "Air": "Colonel"}),
    Rank("general_brigade", "OG", 18, {"Terre": "Général de brigade", "Marine": "Contre-amiral", "Air": "Général de brigade aérienne"}),
    Rank("general_division", "OG", 19, {"Terre": "Général de division", "Marine": "Vice-amiral", "Air": "Général de division aérienne"}),
    Rank("general_corps_armee", "OG", 20, {"Terre": "Général de corps d'armée", "Marine": "Vice-amiral d'escadre", "Air": "Général de corps aérien"}),
    Rank("general_armee", "OG", 21, {"Terre": "Général d'armée", "Marine": "Amiral", "Air": "Général d'armée aérienne"}),
]

RANKS_BY_CODE: dict[str, Rank] = {r.code: r for r in RANKS}

# Ancienneté minimale dans le grade (en années) avant d'être éligible au grade supérieur.
DEFAULT_GRADE_SENIORITY = {
    "soldat": 1, "soldat_1cl": 2, "caporal": 2, "caporal_chef": 3, "caporal_chef_1cl": 4,
    "sergent": 3, "sergent_chef": 4, "adjudant": 4, "adjudant_chef": 5, "major": 5,
    "aspirant": 2, "sous_lieutenant": 3, "lieutenant": 4, "capitaine": 5,
    "commandant": 4, "lieutenant_colonel": 4, "colonel": 5,
    "general_brigade": 4, "general_division": 4, "general_corps_armee": 4,
}


def get_rank(code: str) -> Rank:
    if code not in RANKS_BY_CODE:
        raise ValueError(f"Grade inconnu : {code}")
    return RANKS_BY_CODE[code]


def next_rank(code: str) -> Rank | None:
    current = get_rank(code)
    for rank in RANKS:
        if rank.level == current.level + 1:
            return rank
    return None


def rank_label(code: str, branch: str = "Terre") -> str:
    return get_rank(code).label(branch)


def category_label(code: str) -> str:
    return CATEGORIES[get_rank(code).category]


def ranks_payload() -> list[dict]:
    return [
        {
            "code": r.code,
            "category": r.category,
            "category_label": CATEGORIES[r.category],
            "level": r.level,
            "labels": r.labels,
        }
        for r in RANKS
    ]
