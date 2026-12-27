# Préparer la soutenance

Chaque membre passe trois exercices : **naviguer** dans le code, **modifier** une règle, **diagnostiquer** un bug. Entraînez-vous sur votre machine, puis annulez avec `git checkout .`

## 1. Navigation commentée

**Trajet d'une dépense**, à savoir raconter en ouvrant chaque fichier :

1. `frontend/src/components/ExpenseModal.tsx` : `handleSubmit` contrôle la saisie.
2. `frontend/src/services/apiClient.ts` : `createExpense` envoie le JSON et le JWT.
3. `backend/app/api/routes/expenses.py` : `create_expense` reçoit des données validées par Pydantic.
4. `backend/app/services/expense_service.py` : `create` applique les règles.
5. `backend/app/services/money.py` : conversion et partage.
6. `backend/app/repositories/expense_repository.py` : `add` écrit la dépense et ses parts.

## 2. Modifications en direct

| Demande possible | Où | Contrôle |
|---|---|---|
| Ajouter la catégorie `SANTE` | `models/enums.py`, puis `alembic revision --autogenerate`. Une contrainte CHECK n'est pas détectée : écrire à la main `drop_constraint` et `create_check_constraint`. Côté React : `types/coloc.ts` et `utils/format.ts` | `pytest`, `npm run typecheck` |
| Cache des taux de 1 h | `CACHE_TTL` dans `exchange_rate_service.py` | `pytest -k cache` |
| Mot de passe de 10 caractères | `RegisterIn` dans `schemas/auth.py`, message dans `error_handlers.py`, `minLength` dans `AuthScreen.tsx` | `pytest -k registration` |
| Interdire au créateur de confirmer pour un autre | `assert_transition` dans `settlement_rules.py`. Un test doit échouer : expliquer pourquoi, puis l'adapter | `pytest -k transition` |
| Blocage après 5 échecs | `max_failures` dans `login_limiter.py` | `pytest -k failures` |

## 3. Diagnostic

Méthode : **onglet Réseau** (quelle requête, quel code ?), puis **terminal de l'API**, puis **base**.

| Code | Où chercher |
|---|---|
| 401 | Token expiré ou `JWT_SECRET` modifié |
| 403 | `require_member` ou `assert_transition` |
| 409 | État déjà changé, doublon |
| 422 | Schéma Pydantic ou `DomainValidationError` |
| 503 | PostgreSQL ou Frankfurter indisponible |

Pannes à simuler : arrêter PostgreSQL ; mettre une mauvaise `FRANKFURTER_API_URL` ; retirer `with_for_update()` et lancer `pytest -k simultaneous` (à relancer plusieurs fois : une course ne se produit pas à chaque fois).

## 4. Questions difficiles

**Pourquoi des centimes entiers et pas `Decimal` partout ?**
`Decimal` lit les saisies sans erreur. Ensuite, un entier rend le reste d'une division explicite : on décide à qui va le centime.

**Votre plan est-il vraiment minimal ?**
Oui jusqu'à 12 soldes non nuls, une fois les paires opposées réglées. Avec *n* soldes et *k* sous-groupes de somme nulle, il faut *n − k* virements, donc on maximise *k*. Un test compare 300 groupes aléatoires à une recherche exhaustive. Au-delà, c'est une heuristique, et l'application ne promet pas le minimum.

**Exemple où le glouton échoue ?**
Soldes −8, +3, +5, −4, +2, +2. Le glouton fait 5 virements. En séparant {−8, +3, +5} et {−4, +2, +2}, il en faut 2 + 2 = 4.

**Pourquoi 12 ?**
L'algorithme coûte 2ⁿ × n opérations : environ 49 000 pour 12, plus de 20 millions pour 20.

**Deux personnes confirment en même temps ?**
La première verrouille la ligne du groupe. La seconde attend, relit l'état et reçoit 409.

**Que se passe-t-il si Frankfurter tombe ?**
Dernier taux connu avec sa date, sinon saisie manuelle. Aucun taux n'est inventé, et la source est enregistrée.

**Comment évitez-vous les injections SQL ?**
SQLAlchemy envoie les valeurs séparément de la requête. Il n'y a aucune concaténation.

**Pourquoi un verrou et pas seulement une contrainte SQL ?**
La règle « ne pas dépasser la dette » dépend de plusieurs lignes et tables. Une contrainte CHECK ne voit qu'une ligne.

**Quelles sont les limites du projet ?**
Le compteur de connexions est en mémoire ; un token ne peut pas être révoqué avant 24 h ; une dépense se supprime mais ne se modifie pas ; il n'y a pas de réinitialisation du mot de passe ; les messages du serveur et l'écran de connexion restent en français.
