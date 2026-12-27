# Conformité au sujet

Audit du 26 décembre 2026. « Prêt » signifie : présent et vérifié en local. **Ce ne sont pas des notes** : seul l'enseignant en attribue.

## Bilan sur 100 points

| Critère | Points | Prêts | État et preuve | Reste à faire |
|---|---|---|---|---|
| 1.1 Architecture et qualité | 10 | 10 | Couches `api`, `services`, `repositories`, `models` ; Ruff, Black, ESLint et Prettier sans erreur ; `.env.example` | – |
| 1.2 Base et performance | 10 | 10 | PostgreSQL, Alembic, index, verrou, test anti N+1, seed | – |
| 1.3 Tests | 10 | 10 | 153 tests pytest sur PostgreSQL (99 % de couverture), 7 Vitest, 2 parcours Playwright | – |
| 1.4 Sécurité | 10 | 10 | JWT, bcrypt, 13 routes privées testées sans token, CORS fermé | – |
| 2.1 MVP | 12 | 12 | Parcours complet testé dans un navigateur | – |
| 2.2 Règles métier et API externe | 13 | 13 | Plan minimal, parts exactes, cache et pannes testés | Vérifier un appel Frankfurter réel depuis l'application |
| 2.3 UX et mise en ligne | 10 | 4 | Responsive, chargements, message de réveil | **Déployer (6 pts)** |
| 3.1 Agile, Git, CI | 8 | 0 | Workflow et modèles de rapports prêts | **Kanban, rapports, historique Git, badge vert (8 pts)** |
| 3.2 UML et documentation | 9 | 8 | 6 diagrammes, ADR, déploiement, `/docs` | **Compléter le README (1 pt)** |
| 3.3 Soutenance | 8 | 0 | Guide `SOUTENANCE.md` | **Slides et entraînement (8 pts)** |
| **Total** | **100** | **77** | | **23 dépendent de l'équipe** |

## Audit de la première version et corrections

| Exigence | État initial | Correction | Fichier principal | Priorité |
|---|---|---|---|---|
| Backend Python | Non conforme (Express) | FastAPI, ancien backend supprimé | `backend/app/main.py` | Critique |
| PostgreSQL et ORM | Non conforme (SQLite, SQL manuel) | SQLAlchemy, Alembic | `backend/app/models/` | Critique |
| pytest | Non conforme | Cas des 13 anciens tests repris et étendus | `backend/tests/` | Critique |
| Ruff, Black, ESLint, Prettier | Absents | Configurés, sans règle désactivée dans le code | `pyproject.toml`, `eslint.config.js` | Haute |
| Context API | Absent, `App.tsx` de 1 944 lignes | 4 contextes, composants séparés | `frontend/src/contexts/` | Haute |
| Installation neuve | `npm install` échouait : `esbuild` 0.25 demandé, Vite 8 exige 0.27 ou plus | Dépendance directe inutile retirée, `package-lock.json` ajouté | `package.json` | Haute |
| Confirmation des règlements | Un créateur débiteur se validait lui-même | Interdit | `settlement_rules.py` | Haute |
| Plafond des règlements | Aucun | Plafond, réservation, verrou | `settlement_service.py` | Haute |
| Simplification | Parfois un virement de trop | Minimum garanti jusqu'à 12 soldes | `debt_simplifier.py` | Haute |
| Pourcentages | 99,99 % refusé | Tolérance d'arrondi, total exact | `money.py` | Moyenne |
| Taux de secours | Taux fixes écrits dans le code, présentés comme cache | Dernier taux réel daté, ou saisie manuelle | `exchange_rate_service.py` | Haute |
| Secret JWT | Temporaire s'il manquait | Obligatoire, 32 caractères | `config.py` | Haute |
| Annuaire | Tous les emails consultables | Connaissances ou email exact | `user_repository.py` | Moyenne |
| Affichage arabe | Montants et sens des dettes inversés | Corrigé | `index.css`, `DebtGraphView.tsx` | Moyenne |

## Limites de la vérification

- **Aucun déploiement n'a été effectué.**
- Le workflow GitHub n'a pas tourné sur GitHub. Ses commandes ont réussi en local, sur une installation neuve.
- Les images Docker n'ont pas été construites ; seule la syntaxe de `docker-compose.yml` est validée.
- Le format de l'API Frankfurter a été contrôlé sur une réponse réelle. L'application a été testée avec une API simulée ou coupée.
- Changements volontaires : le rôle `ADMIN`, jamais utilisé, et les fichiers d'AI Studio ont été retirés. Le bénéficiaire peut désormais annuler un règlement qu'il n'a pas reçu.
