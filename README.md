# Simulateur RH — Armée française

Simulateur de **gestion administrative du personnel militaire** : dossiers individuels,
hiérarchie détaillée, promotions, mutations, nominations aux postes de commandement,
recrutement, formations, organigramme interactif et simulation temporelle.

> Application de simulation avec des données entièrement fictives (noms, matricules,
> parcours). Aucun lien avec une institution réelle.

---

## 1. Installation sous Windows

### Prérequis

- **Python 3.10 ou supérieur** ([python.org](https://www.python.org/downloads/)) — cochez *Add Python to PATH*.
- **Node.js 18 ou supérieur** ([nodejs.org](https://nodejs.org/)) — nécessaire uniquement
  pour reconstruire l'interface (le dépôt contient déjà une version construite).

### Lancement

1. Double-cliquez sur **`start_windows.bat`** (ou exécutez-le depuis un terminal).
2. Le script crée l'environnement Python virtuel, installe les dépendances, construit
   l'interface si nécessaire, puis démarre le serveur.
3. Votre navigateur s'ouvre sur **http://127.0.0.1:8000**.

Au premier lancement, la base de données SQLite est créée et **initialisée
automatiquement** : 500 dossiers militaires fictifs, un état-major, 5 régiments,
bataillons, compagnies, sections et groupes, des postes de commandement (dont certains
vacants), des promotions et mutations en attente, des évaluations et formations.

Toutes les données sont conservées dans `backend/data/simulateur.db` : fermer puis
relancer l'application ne fait rien perdre.

### Mode développeur (modification du code)

- Backend : `cd backend && pip install -r requirements.txt && python -m uvicorn app.main:app --reload`
- Frontend : `cd frontend && npm install && npm run dev` → http://127.0.0.1:5173 (proxy API automatique).
- Ou simplement **`start_dev.bat`**.

### Tests automatisés

```bash
cd backend
pip install pytest httpx
python -m pytest tests -q
```

ou double-cliquez sur `run_tests.bat`. Les tests couvrent notamment :

- unicité des matricules et **grade unique par militaire** ;
- une promotion modifie **réellement** le grade, la date de grade et l'historique ;
- une promotion inéligible est refusée par les règles ;
- une mutation met à jour l'affectation et l'historique ;
- un poste de commandement ne peut pas avoir deux titulaires simultanés ;
- une nomination exige le grade minimal ;
- l'arborescence des unités **ne peut pas créer de boucle** ;
- les promotions/mutations programmées s'exécutent lors du passage du temps ;
- les départs en retraite libèrent les postes ;
- les données sont **conservées après redémarrage** ;
- sauvegarde/restauration et incorporation des recrues.

---

## 2. Architecture technique

| Composant | Technologie |
|---|---|
| Frontend | React 18 + TypeScript, Vite |
| Styles | Tailwind CSS |
| Graphiques | Recharts |
| Tableaux | TanStack Table |
| Icônes | Lucide |
| Backend | Python 3 + FastAPI |
| ORM | SQLAlchemy 2 |
| Base de données | SQLite (migration PostgreSQL possible via `SRHM_DATABASE_URL`) |
| Tests | pytest + TestClient FastAPI |

```
├── start_windows.bat        # Lancement simple (Windows)
├── start_dev.bat            # Mode développeur
├── run_tests.bat            # Tests automatisés
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py          # Point d'entrée FastAPI
│   │   ├── database.py      # Connexion SQLite/PostgreSQL
│   │   ├── models.py        # Modèles ORM
│   │   ├── schemas.py       # Validation Pydantic
│   │   ├── ranks.py         # Référentiel des grades (Terre, Marine, Air…)
│   │   ├── services.py      # Logique métier (promotions, mutations, simulation)
│   │   ├── seed.py          # Génération des 500 dossiers et de l'organigramme
│   │   └── routers/         # API REST (personnel, unités, promotions, mutations…)
│   └── tests/               # Tests automatisés
├── frontend/
│   ├── src/api/             # Client HTTP
│   ├── src/components/      # Layout, barre latérale, composants UI
│   ├── src/context/         # Horloge de simulation, notifications
│   ├── src/pages/           # Les 9 modules
│   └── dist/                # Build de production servi par le backend
└── docs/FONCTIONNALITES.md  # Documentation détaillée
```

### Migration PostgreSQL

Définissez la variable d'environnement avant le lancement :

```bat
set SRHM_DATABASE_URL=postgresql://utilisateur:motdepasse@localhost/simulateur
```

Le schéma est créé automatiquement.

### Déploiement serveur

```bash
cd frontend && npm install && npm run build
cd ../backend && pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Le backend sert alors l'interface construite (`frontend/dist`) et l'API sur le même port.

---

## 3. Vue d'ensemble des modules

| Module | Rôle |
|---|---|
| **Tableau de bord** | Statistiques d'effectifs, graphiques interactifs, postes vacants, demandes en attente, évolution dans le temps |
| **Effectifs** | Liste complète, recherche globale, filtres combinables, tri, pagination |
| **Fiche individuelle** | Dossier complet : identité, situation militaire, historique chronologique, évaluations, formations, actions (promotion, mutation, formation, évaluation, modification) |
| **Organigramme** | Arbre hiérarchique interactif (état-major → régiments → bataillons → compagnies → sections → groupes), déplacement des militaires, création d'unités |
| **Promotions** | Éligibilité détaillée, propositions, validation/refus, programmation, historique |
| **Mutations** | Demandes individuelles ou groupées, validation hiérarchique, programmation, exécution |
| **Nominations** | Postes de commandement : nommer, remplacer, relever — grade minimal contrôlé |
| **Recrutement & Formation** | Incorporation des recrues, catalogue des formations, suivi et validation |
| **Journal administratif** | Chronologie complète et consultable de toutes les décisions |
| **Paramètres** | Règles d'avancement configurables, sauvegardes, export/import CSV/JSON |

La **barre supérieure** contient l'horloge de simulation : pause/lecture, avance d'un
jour, d'une semaine ou d'un mois, et réglage de la vitesse.

Le détail complet des fonctionnalités et des règles est décrit dans
[docs/FONCTIONNALITES.md](docs/FONCTIONNALITES.md).

---

## 4. Note importante

Toutes les personnes, unités, matricules, décorations et parcours contenus dans cette
application sont **fictifs** et générés aléatoirement. Ce projet est un jeu de gestion
et un support pédagogique, sans aucune valeur administrative réelle.
