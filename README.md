# ColocDZ

[![CI](https://github.com/ghiles-security/ColocDZ1/actions/workflows/ci.yml/badge.svg)](https://github.com/ghiles-security/ColocDZ1/actions/workflows/ci.yml)

Application web pour colocataires et groupes d'étudiants : noter les dépenses communes, convertir les devises en dinars et savoir **qui doit combien à qui, en un minimum de virements**.

## Équipe et liens

> Les liens seront ajoutés après la mise en ligne.

| | |
|---|---|
| Said Aghiles BENMOUMENE | Base de données, tests et mise en ligne |
| Axcel HAMADOUCHE | Backend |
| Rania SAIDI | Frontend |
| Application (Vercel) | `[À COMPLÉTER : URL]` |
| API (Render) | `[À COMPLÉTER : URL]` |
| Documentation de l'API | `[À COMPLÉTER : URL de l'API]/docs` |
| Tableau Kanban | `[À COMPLÉTER : lien public]` |

## Fonctionnalités

- Inscription, connexion, groupes et membres.
- Dépenses à parts égales, montants exacts ou pourcentages. La somme des parts égale **toujours** le montant payé.
- Dépenses en EUR, USD, GBP, CAD, MAD ou TND, converties au taux du jour (API Frankfurter).
- Tableau d'équilibre et plan de remboursement simplifié.
- Règlements `PROPOSE → CONFIRME | ANNULE`, plafonnés à la dette réelle.
- Export CSV, thème sombre, interface en français et en arabe.

## Technologies

| Partie | Outils |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic, Alembic |
| Base de données | PostgreSQL 16 |
| Sécurité | JWT (PyJWT), bcrypt |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, Context API |
| Qualité | pytest, Ruff, Black, ESLint, Prettier, Vitest, Playwright, GitHub Actions |

## Lancer le projet en local

Prérequis : Python 3.12, Node.js 22 et PostgreSQL 16 (ou Docker).

**1. Base de données**

```bash
docker compose up -d db
docker compose exec db createdb -U colocdz colocdz_test   # base réservée aux tests
```

Sans Docker, créer dans PostgreSQL un utilisateur `colocdz` et les bases `colocdz` et `colocdz_test`.

**2. Backend** (http://localhost:8000, documentation sur `/docs`)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate            # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                 # puis remplir JWT_SECRET
alembic upgrade head                 # crée les tables
python -m app.db.seed                # données de démonstration
uvicorn app.main:app --reload
```

**3. Frontend** (http://localhost:5173), dans un second terminal

```bash
cd frontend
npm ci
npm run dev
```

## Comptes de démonstration

Comptes **fictifs**, créés par `python -m app.db.seed`. Mot de passe commun : `ColocDZ2026!`

| Email | Rôle |
|---|---|
| `amine@colocdz.dz` | Créateur de « Coloc Bab Ezzouar F3 », membre du voyage |
| `sara@colocdz.dz` | Membre de la colocation |
| `karim@colocdz.dz` | Membre de la colocation, règlement en attente |
| `yasmine@colocdz.dz` | Créatrice de « Week-end Béjaïa », membre de la colocation |
| `mehdi@colocdz.dz` | Membre du voyage |

## Vérifier la qualité

```bash
# Dans backend/
ruff check . && black --check . && pytest --cov=app

# Dans frontend/
npm run lint && npm run format:check && npm test && npm run build
npm run test:e2e    # facultatif : API, frontend et données de démonstration requis
                    # (première fois : npx playwright install chromium)
```

## Organisation

```
backend/
  app/api/            routes HTTP, dépendances, gestion des erreurs
  app/services/       logique métier (argent, dettes, règlements, taux)
  app/repositories/   requêtes SQLAlchemy
  app/models/         tables
  app/schemas/        validation Pydantic
  migrations/         migrations Alembic
  tests/              tests unitaires et d'intégration
frontend/
  src/components/     interface
  src/contexts/       état partagé (session, groupes, préférences)
  src/services/       client de l'API
docs/                 UML, ADR, déploiement, sprints, conformité, soutenance
```

## Documentation

[UML (6 diagrammes)](docs/UML.md) · [Décisions d'architecture](docs/ADR.md) · [Déploiement](docs/DEPLOYMENT.md) · [Sprint 1](docs/SPRINT_1.md) · [Sprint 2](docs/SPRINT_2.md) · [Conformité au sujet](docs/CONFORMITE.md) · [Préparer la soutenance](docs/SOUTENANCE.md)

## Déploiement
- Frontend (Vercel) : https://colocdz-silk.vercel.app
- Backend (Render) : https://colocdz.onrender.com
- Documentation API : https://colocdz.onrender.com/docs
