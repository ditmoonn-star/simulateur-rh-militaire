# Documentation des fonctionnalités

Ce document décrit en détail les règles appliquées par le simulateur et le
fonctionnement de chaque module.

## 1. Hiérarchie des grades

Le référentiel (`backend/app/ranks.py`) définit 21 grades répartis en 5 catégories,
avec les libellés propres à chaque armée (Terre, Marine, Air et Espace, Gendarmerie) :

| Catégorie | Grades (libellé Terre) |
|---|---|
| Militaires du rang | Soldat, Soldat de 1re classe, Caporal, Caporal-chef, Caporal-chef de 1re classe |
| Sous-officiers | Sergent, Sergent-chef, Adjudant, Adjudant-chef, Major |
| Officiers subalternes | Aspirant, Sous-lieutenant, Lieutenant, Capitaine |
| Officiers supérieurs | Commandant, Lieutenant-colonel, Colonel |
| Officiers généraux | Général de brigade → Général d'armée |

La Marine nationale utilise ses appellations (Second maître, Maître, Premier maître,
Enseigne de vaisseau, Lieutenant de vaisseau, Capitaine de corvette/frégate/vaisseau,
Contre-amiral, Vice-amiral, Amiral…) ; l'armée de l'Air et de l'Espace dispose de ses
libellés de généraux aériens.

**Distinctions garanties par le modèle de données :**

- **Grade** : champ unique `rank_code` + date de prise de grade → un militaire ne
  possède jamais deux grades simultanément.
- **Fonction / poste occupé** : table `positions` (poste de l'unité) reliée au
  militaire titulaire, avec date de prise de fonction. Un capitaine peut donc
  commander une unité sans avoir le grade de commandant.
- **Supérieur hiérarchique direct** : calculé dynamiquement à partir du commandant
  de l'unité de rattachement (ou de l'unité mère si le militaire commande lui-même
  son unité) — aucune boucle possible.
- **Ancienneté** : dates d'incorporation et de prise de grade ; temps de service et
  ancienneté dans le grade calculés à la date du jeu.

## 2. Organigramme

Chaque unité possède : type (état-major, régiment, bataillon, compagnie, section,
groupe), unité mère, commandant (via son poste de commandement), garnison, effectif
théorique, effectif réel (présents) et effectif cumulé des subordonnés.

Actions disponibles depuis le module **Organigramme** :

- développer/réduire chaque branche ;
- sélectionner une unité : postes, personnel, historique administratif ;
- déplacer un militaire (bouton « déplacer » sur une ligne du personnel puis
  « Déplacer ici » sur l'unité cible) — la mutation est enregistrée dans l'historique
  individuel et le journal ;
- créer une sous-unité sous l'unité sélectionnée ;
- relever le titulaire d'un poste.

Une unité ne peut pas devenir sa propre descendante (contrôle anti-boucle, testé).

## 3. Dossiers individuels

La fiche individuelle rassemble :

- **Identité** : matricule unique, nom, prénom, naissance, incorporation, arme,
  spécialité, statut ;
- **Situation militaire** : grade, fonction, unité, supérieur direct, dates ;
- **Carrière** : historique chronologique complet (promotions passées, mutations,
  nominations, formations, décorations fictives, évaluations) ;
- **Situation administrative** : en activité, en formation, en mutation, en
  disponibilité, en attente d'affectation, en retraite.

Tous les dossiers sont consultables, recherchables et modifiables ; chaque
modification est consignée dans l'historique individuel et le journal global.

## 4. Promotions

Une promotion **n'est jamais automatique** par défaut : elle exige une décision.

1. Le module « Promotions » liste les militaires et leur rapport d'éligibilité :
   ancienneté dans le grade, ancienneté de service, moyenne des évaluations,
   formations validées (si la règle l'exige), quota restant.
2. Le joueur **propose** une promotion (grade suivant immédiat, aucun saut permis).
3. Le joueur **valide** (application immédiate) ou **refuse**, ou **programme** une
   date d'effet : la promotion s'exécutera au fil de la simulation.
4. Toute promotion effective modifie réellement le grade en base, réinitialise la
   date de prise de grade, alimente l'historique et le journal.

**Règles configurables** (module Paramètres) : ancienneté minimale par grade,
ancienneté de service minimale, évaluation minimale sur 20, formation obligatoire,
quotas annuels par catégorie. Une option d'avancement automatique existe mais est
désactivée par défaut.

Une demande devient invalide si le grade du militaire a changé entre-temps (elle est
refusée avec un message explicite).

## 5. Mutations et affectations

- Demande de mutation pour un ou plusieurs militaires (mutation groupée), vers une
  unité cible, avec motif et date de programmation éventuelle.
- Statuts : en attente → validée (exécution immédiate) / programmée (exécution
  automatique à la date choisie) / refusée / exécutée.
- Un militaire programmé passe en situation « en mutation ».
- Un militaire qui commande une unité est automatiquement relevé de son poste de
  commandement lors de son départ.
- Possibilité d'associer un poste de destination (le poste doit appartenir à l'unité
  cible et être vacant).
- Chaque mutation exécutée met à jour l'affectation en base, l'historique individuel
  et le journal.

## 6. Nominations aux postes de commandement

Chaque poste (chef de section, commandant de compagnie ou de bataillon, commandant en
second, chef de corps, responsables d'état-major…) possède une unité de rattachement,
un grade minimal recommandé, un titulaire éventuel et des dates de fonction.

- **Nommer** : seuls les militaires atteignant le grade minimal sont proposés
  (les autres sont visibles mais bloqués) ; le poste doit être vacant.
- **Remplacer** : relève l'ancien titulaire puis nomme le nouveau.
- **Relever** : libère le poste ; si c'est un poste de commandement, le commandement
  de l'unité redevient vacant.
- Le commandant d'unité est mis à jour pour les postes de commandement.

## 7. Simulation temporelle

L'horloge interne (barre supérieure) gère pause/lecture, l'avance d'un jour, d'une
semaine, d'un mois et la vitesse (jours par tick). Le temps s'écoule jour par jour et
produit réellement :

- l'exécution des promotions et mutations programmées ;
- la fin des formations en cours (retour en activité) ;
- les départs en retraite à l'âge configuré (libération des postes, historique) ;
- l'arrivée mensuelle de nouvelles recrues en attente d'affectation ;
- les instantanés mensuels d'effectifs (courbe d'évolution du tableau de bord).

## 8. Recrutement et formation

- Génération de candidatures ; chaque recrue est en « attente d'affectation ».
- **Incorporation** : choix de l'unité, du grade initial (militaires du rang ou
  sous-officiers), de la spécialité, de la date, et éventuellement d'une formation
  initiale.
- Catalogue de formations fictives associées aux spécialités (création possible).
- Suivi des formations en cours et validation manuelle ou automatique à échéance.

## 9. Sauvegarde et fiabilité

- Chaque opération est **commitée immédiatement** en base (SQLite) : la persistance
  est automatique.
- **Points de sauvegarde** JSON horodatés (module Paramètres) avec restauration.
- **Exportation** : CSV du personnel (Excel-compatible, séparateur `;`) et JSON
  complet de la base.
- **Importation** : restauration d'un export JSON.
- Validation systématique des formulaires côté API (Pydantic) : matricules uniques,
  grades et statuts connus, dates cohérentes, niveaux de grade valides.
- Journal global inaltérable de toutes les décisions.

## 10. API REST (extrait)

| Méthode & route | Rôle |
|---|---|
| `GET /api/personnel` | Recherche/filtres du personnel |
| `POST/PUT /api/personnel` | Création et modification de dossiers |
| `POST /api/personnel/{id}/transfer` | Transfert direct (organigramme) |
| `POST /api/personnel/{id}/evaluations` | Ajout d'une évaluation |
| `GET /api/units/tree` · `GET /api/units/{id}` | Organigramme et détail d'unité |
| `POST /api/units` · `PUT /api/units/{id}` | Création / modification d'unité |
| `GET/POST /api/positions` · `POST /api/positions/{id}/appoint\|relieve` | Postes et nominations |
| `GET /api/promotions/eligible` · `POST /api/promotions` · `POST /api/promotions/{id}/decision` | Avancements |
| `GET/POST /api/mutations` · `POST /api/mutations/{id}/decision` | Mutations |
| `GET/POST /api/recruitment/...` | Recrues, incorporation, formations |
| `GET /api/dashboard/stats` | Statistiques du tableau de bord |
| `GET/PUT /api/settings` | Règles administratives |
| `GET/POST/PUT /api/simulation...` | Horloge de simulation |
| `GET /api/journal` | Journal administratif |
| `GET /api/backup/...` | Export CSV/JSON, sauvegardes, restauration |
