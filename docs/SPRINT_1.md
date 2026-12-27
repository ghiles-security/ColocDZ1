# Sprint 1 (semaines 1 et 2)

> ⚠️ Les passages `[À COMPLÉTER]` doivent être remplis par l'équipe, à partir de ce qui s'est réellement passé.

## Objectifs

- Valider la conception : cas d'utilisation, modèle de données, premiers diagrammes.
- Mettre en place l'authentification, les groupes et les membres.
- Construire le calcul exact des montants.

## Résultats

- Authentification JWT, mots de passe hachés avec bcrypt, gestion des groupes et des membres.
- Partages égaux, exacts et en pourcentages, en centimes entiers.
- Interface React et premiers tests.

## Tâches par membre

| Membre | Tâches | Preuves (PR, commits) |
|---|---|---|
| Axcel HAMADOUCHE (Backend) | Structure de l'API (3 couches), vérification UML séquence et activité, authentification JWT/bcrypt et rôles, dépenses en centimes entiers, taux de change Frankfurter (cache 6 h, délai 4 s) | Code socle backend vérifié, `/docs` validé, `docs/UML.md` (diagrammes 3 et 5) |
| Rania SAIDI (Frontend) | **Écrans (React, TypeScript, Tailwind CSS)** : nombre et total des dépenses affichées, calculés en centimes entiers, mis à jour selon la recherche et la catégorie, en français et en arabe (`ExpensesTab.tsx`). **UML** : comparaison des diagrammes « cas d’utilisation » et « états » avec les écrans, ajout des deux actions manquantes | PR [#8](https://github.com/ghiles-security/ColocDZ1/pull/8) et [#10](https://github.com/ghiles-security/ColocDZ1/pull/10) |
| `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |

## Obstacles

- 10 000 DA partagés en 3 : 3 × 3 333,33 = 9 999,99. Il manquait un centime.
- Le diagramme des cas d’utilisation oubliait deux actions présentes à l’écran : modifier et supprimer une dépense.

## Changement de Cap et Leçons Apprises

- **Changement de cap** : abandon des nombres décimaux flottants au profit de centimes entiers.
- **Leçon** : écrire d'abord le test « la somme des parts égale le total » révèle vite les erreurs d'arrondi.
- **Leçon** : mettre à jour les diagrammes en même temps que le code évite les écarts entre la documentation et le site.
