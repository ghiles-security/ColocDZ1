# Décisions d'architecture (ADR)

## ADR-01 : Modélisation de l'argent, dettes et concurrence

**Contexte.** `0.1 + 0.2` ne vaut pas `0.3` en flottant, et 10 000 DA ne se divisent pas exactement par 3. De plus, deux personnes peuvent rembourser la même dette au même instant.

**Alternatives pour les montants**

| Option | Verdict |
|---|---|
| `float` | Rejeté : erreurs d'arrondi |
| `NUMERIC` partout | Exact, mais n'indique pas à qui donner le centime restant |
| **Centimes entiers (`BIGINT`)** | **Retenu** : additions exactes, reste explicite |

`Decimal` lit les saisies et les taux ; tout le reste est en entiers. Les taux sont stockés en millionièmes. Le reste d'une division va un centime à la fois aux premiers participants, ou aux plus grandes fractions pour les pourcentages (méthode de Hamilton). Un total de 99,99 % dû aux arrondis (3 × 33,33) est accepté si l'écart ne dépasse pas 0,005 % par participant.

**Simplification des dettes.** Minimiser les virements revient à former le plus grand nombre de sous-groupes dont les soldes s'annulent. Le problème est NP-difficile.

| Option | Verdict |
|---|---|
| Glouton seul | Rapide, au plus `n − 1` virements, mais parfois un de trop |
| **Programmation dynamique sur les sous-ensembles** | **Retenu jusqu'à 12 soldes non nuls** : minimum garanti, en O(2ⁿ × n) |
| Repli glouton au-delà de 12 | Retenu : l'API renvoie alors `isOptimal: false` et l'interface n'annonce pas de minimum |

**Concurrence.** Chaque écriture financière verrouille la ligne du groupe (`SELECT … FOR UPDATE`), puis recalcule les soldes. Les propositions en attente réservent leur montant, ce qui empêche les doublons. Le montant est revérifié à la confirmation, car une dépense a pu être supprimée entre-temps. Contrepartie : les écritures d'un même groupe passent l'une après l'autre, ce qui est sans effet à cette échelle.

## ADR-02 : API Frankfurter, cache et performance

**Contexte.** Le taux vient d'un service externe qui peut être lent ou en panne. On ne doit jamais présenter un taux inventé comme officiel.

**Décision.** Dans l'ordre :

1. cache PostgreSQL de moins de 6 heures (`FRANKFURTER_CACHE`) ;
2. appel à l'API, délai de 4 s (`FRANKFURTER_LIVE`) ;
3. API en panne : dernier taux connu, avec sa vraie date (`FALLBACK_CACHE`) ;
4. aucun taux connu : l'utilisateur saisit le taux (`MANUAL`), sinon erreur 503.

La source, la date et le taux sont enregistrés avec la dépense : un ancien solde ne change jamais quand le taux évolue. L'appel réseau a lieu **avant** le verrou, pour ne pas bloquer le groupe.

**Alternatives rejetées.** Appel à chaque saisie (lent, fragile), tâche planifiée (payante), taux de secours écrits dans le code (présents dans la première version, mais trompeurs).

**Performance.** Un index couvre chaque clé étrangère et chaque tri. Les dépenses et leurs parts sont lues en un nombre fixe de requêtes (`selectinload`, `joinedload`). Un test échoue si ce nombre augmente avec les données.

## ADR-03 : Sécurité et hébergement gratuit

- **Mots de passe** : bcrypt, coût 12. Au-delà de 10 échecs en 5 minutes, un email est bloqué temporairement. Limite connue : ce compteur est en mémoire, donc propre à une seule instance.
- **JWT** HS256 de 24 h. L'API refuse de démarrer si `JWT_SECRET` fait moins de 32 caractères. Le secret étant fixe, les sessions survivent à un redémarrage.
- **Stockage du token** : `sessionStorage`. En mémoire seule, un rechargement déconnectait l'utilisateur ; `localStorage` aurait gardé le token après la fermeture. Risque accepté : une faille XSS pourrait le lire. React échappe les textes affichés, ce qui réduit ce risque.
- **Accès** : chaque route de groupe vérifie l'appartenance, puis le rôle (`OWNER` ou `MEMBER`). Un débiteur ne confirme jamais son propre paiement, même s'il a créé le groupe.
- **Données personnelles** : la recherche ne montre que des personnes déjà connues, ou un email exact.
- **CORS** : liste fermée, `*` est ignoré.
- **Render gratuit** : le serveur s'endort. `GET /health` ne touche pas la base et le frontend affiche un message d'attente. Les migrations s'exécutent au démarrage, car `preDeployCommand` est payant.
- **PostgreSQL chez Neon** : le disque de Render est éphémère, les données doivent vivre ailleurs.

## ADR-04 : Remplacement d'Express et SQLite

La première version utilisait Express, SQLite et du SQL manuel. Le sujet impose Python, PostgreSQL et un ORM. Le backend a été réécrit et l'ancien supprimé. Le frontend et le format JSON ont été conservés ; `App.tsx` (1 944 lignes) a été découpé en composants et en contextes React.
