# Sprint 2 (semaines 3 et 4)

> ⚠️ Les passages `[À COMPLÉTER]` doivent être remplis par l'équipe, à partir de ce qui s'est réellement passé.

## Objectifs

- Simplifier les dettes et gérer les règlements.
- Intégrer l'API Frankfurter avec un cache.
- Aligner le projet sur les technologies du sujet et préparer le déploiement.

## Résultats

- Backend FastAPI, SQLAlchemy et PostgreSQL, migrations Alembic.
- Simplification optimale jusqu'à 12 soldes non nuls.
- Règlements plafonnés et protégés contre les demandes simultanées.
- Tests unitaires, d'intégration et de bout en bout, CI GitHub Actions.

## Tâches par membre

| Membre | Tâches | Preuves (PR, commits) |
|---|---|---|
| Axcel HAMADOUCHE (Backend) | Simplification des dettes (`EXACT_LIMIT = 12`), règlements avec verrou anti-concurrence, route `PUT` modifier une dépense, mise à jour UML, tests limites des 12 soldes, relecture `ADR-01`/`ADR-02` | Branches fusionnées : `feat/api-edit-expense` (`dc7347e`), `docs/uml-edit-expense` (`4c91496`), `test/debt-limits` (`81fbe3d`) |
| Rania SAIDI (Frontend) | Filtre des règlements, modification d’une dépense, mobile et thème sombre | PR [#6](https://github.com/ghiles-security/ColocDZ1/pull/6), [#7](https://github.com/ghiles-security/ColocDZ1/pull/7), [#9](https://github.com/ghiles-security/ColocDZ1/pull/9) |
| `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |

### Détail du frontend (Rania SAIDI)

| Tâche | Travail réalisé | Fichier | Preuve |
|---|---|---|---|
| Filtre des règlements | Quatre boutons : Tous, En attente, Confirmés, Annulés, avec deux tests | `SettlementsTab.tsx` | [#6](https://github.com/ghiles-security/ColocDZ1/pull/6) |
| Modifier une dépense | Un bouton crayon ouvre le formulaire déjà rempli | `ExpenseModal.tsx` | [#7](https://github.com/ghiles-security/ColocDZ1/pull/7) |
| Mobile | Les boutons du formulaire passent à la ligne sur petit écran | `ExpenseModal.tsx` | [#9](https://github.com/ghiles-security/ColocDZ1/pull/9) |
| Thème sombre | L’icône du calendrier est maintenant visible | `index.css` | [#9](https://github.com/ghiles-security/ColocDZ1/pull/9) |

## Obstacles

- Une dette pouvait être remboursée deux fois, ou au-delà de son montant.
- Trois parts de 33,33 % totalisent 99,99 % et étaient refusées.
- L'algorithme glouton proposait parfois un virement de trop.
- Dans le formulaire de dépense, l’icône du calendrier était presque invisible en thème sombre et le bouton « Pourcentages » était coupé sur téléphone.

## Changement de Cap et Leçons Apprises

- **Changement de cap** : la première version (Express et SQLite) ne respectait pas le sujet. Le backend a été réécrit en Python avec PostgreSQL, en gardant le frontend.
- **Leçon** : comparer les choix techniques au cahier des charges dès la première semaine aurait évité cette réécriture.
- **Leçon** : un contrôle dans l'interface ne suffit pas. Seul un verrou en base empêche deux demandes simultanées de passer.
- **Leçon** : tester chaque écran sur téléphone et en thème sombre avant de l’envoyer, pas seulement sur ordinateur.
