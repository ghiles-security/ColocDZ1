# Modélisation UML

Les six diagrammes décrivent le code actuel. Les noms sont ceux des fichiers de `backend/app`.

## 1. Cas d'utilisation

```mermaid
flowchart LR
  V(["Visiteur"])
  M(["Membre"])
  O(["Créateur du groupe"])
  F(["API Frankfurter v2"])
  O -- "hérite de" --> M

  subgraph S["ColocDZ"]
    U1("S'inscrire, se connecter")
    U2("Créer un groupe")
    U3("Ajouter un membre")
    U4("Quitter le groupe")
    U5("Ajouter une dépense partagée")
    U6("Convertir une devise en DZD")
    U7("Consulter les soldes et le plan simplifié")
    U8("Proposer un règlement")
    U9("Confirmer un règlement reçu")
    U10("Annuler un règlement")
    U11("Exporter les dépenses en CSV")
    U12("Retirer un membre")
    U13("Supprimer le groupe")
    U14("Modifier une dépense")
    U15("Supprimer une dépense")
  end

  V --> U1
  M --> U2 & U3 & U4 & U5 & U7 & U8 & U9 & U10 & U11 & U14 & U15
  O --> U12 & U13
  U6 -. "extend : devise étrangère" .-> U5
  U6 --> F
```

## 2. Classes (modèle de données)

Source : `models/entities.py`. Les montants sont des centimes entiers.

```mermaid
classDiagram
  class User {
    +int id
    +str full_name
    +str email
    +str password_hash
    +datetime created_at
  }
  class Group {
    +int id
    +str name
    +str description
    +GroupCategory category
    +str base_currency
    +int created_by
    +datetime created_at
  }
  class GroupMember {
    +int id
    +int group_id
    +int user_id
    +MemberRole role
    +datetime joined_at
  }
  class Expense {
    +int id
    +int group_id
    +int paid_by_user_id
    +int created_by_user_id
    +str description
    +ExpenseCategory category
    +Currency original_currency
    +int original_amount_centimes
    +int exchange_rate_micros
    +RateSource rate_source
    +date rate_date
    +int amount_dzd_centimes
    +SplitMode split_mode
    +date expense_date
    +datetime created_at
  }
  class ExpenseShare {
    +int id
    +int expense_id
    +int user_id
    +int share_dzd_centimes
    +int percentage_bps
  }
  class Settlement {
    +int id
    +int group_id
    +int from_user_id
    +int to_user_id
    +int amount_dzd_centimes
    +SettlementStatus status
    +PaymentMethod method
    +str note
    +int proposed_by_user_id
    +int confirmed_by_user_id
    +datetime created_at
    +datetime updated_at
  }
  class ExchangeRateCache {
    +int id
    +Currency base_currency
    +int rate_micros
    +date rate_date
    +datetime fetched_at
    +datetime expires_at
  }
  class ExpenseService {
    +create(group_id, actor_id, data) Expense
    +update(group_id, actor_id, expense_id, data) Expense
    +delete(group_id, actor_id, expense_id)
  }
  class SettlementService {
    +propose(...) Settlement
    +transition(group_id, actor_id, settlement_id, target) Settlement
  }
  class ExchangeRateService {
    +get_rate(currency, manual_rate, force_refresh) RateResult
  }

  User "1" <-- "0..*" Group : créé par
  User "1" <-- "0..*" GroupMember : utilisateur
  Group "1" *-- "1..*" GroupMember : contient
  Group "1" *-- "0..*" Expense : contient
  Group "1" *-- "0..*" Settlement : contient
  Expense "1" *-- "1..*" ExpenseShare : répartie en
  User "1" <-- "0..*" Expense : payée par
  User "1" <-- "0..*" ExpenseShare : due par
  User "2" <-- "0..*" Settlement : de, vers  
  User "1" <-- "0..*" Expense : saisie par
  User "1" <-- "0..*" Settlement : proposé par
  User "0..1" <-- "0..*" Settlement : confirmé par
  ExpenseService ..> Expense : crée
  ExpenseService ..> ExchangeRateService : utilise
  SettlementService ..> Settlement : gère
  ExchangeRateService ..> ExchangeRateCache : lit, met à jour
```

## 3. Séquence : ajouter une dépense en euros

```mermaid
sequenceDiagram
  autonumber
  actor U as Membre
  participant W as Frontend React
  participant R as Route expenses.py
  participant S as ExpenseService
  participant X as ExchangeRateService
  participant P as PostgreSQL
  participant F as API Frankfurter

  U->>W: 24 EUR, parts égales
  W->>R: POST /api/groups/{id}/expenses (JWT)
  alt Token absent ou invalide
    R-->>W: 401
  end
  R->>S: create(group_id, actor_id, data)
  S->>P: Le groupe existe ? L'acteur est membre ?
  alt Groupe inconnu ou non-membre
    S-->>W: 404 ou 403
  end
  S->>X: get_rate(EUR, manual_rate)
  X->>P: Taux EUR en cache ?
  alt Cache de moins de 6 h
    P-->>X: taux (FRANKFURTER_CACHE)
  else Cache absent ou expiré
    X->>F: GET /v2/rate/EUR/DZD (délai 4 s)
    alt Réponse valide
      F-->>X: date, taux
      X->>P: INSERT ... ON CONFLICT DO UPDATE
      Note over X: FRANKFURTER_LIVE
    else Panne, ancien taux connu
      Note over X: FALLBACK_CACHE
    else Panne, aucun taux, taux saisi
      Note over X: MANUAL
    else Panne, aucun taux
      X-->>W: 503, saisie manuelle proposée
    end
  end
  X-->>S: taux, date, source
  S->>S: convert_to_dzd()
  S->>P: BEGIN, SELECT groupe FOR UPDATE
  S->>S: compute_shares()
  alt Données incohérentes
    S-->>W: 422, transaction annulée
  end
  S->>P: INSERT dépense et parts, COMMIT
  S-->>R: Expense
  R-->>W: 201 Created
  W->>R: GET /api/groups/{id}
  R-->>W: soldes et plan recalculés
```

## 3 bis. Séquence : modifier une dépense

```mermaid
sequenceDiagram
  autonumber
  actor U as Membre
  participant W as Frontend React
  participant R as Route expenses.py
  participant S as ExpenseService
  participant X as ExchangeRateService
  participant P as PostgreSQL
  U->>W: Modifier montant, devise ou parts
  W->>R: PUT /api/groups/{id}/expenses/{expense_id} (JWT)
  alt Token absent ou invalide
    R-->>W: 401
  end
  R->>S: update(group_id, actor_id, expense_id, data)
  S->>P: Verifier groupe, membre et depense
  alt Groupe/depense inconnu ou non-membre
    S-->>W: 404 ou 403
  end
  alt Devise inchangee et aucun taux manuel
    Note over S: Conserve le taux d'origine
  else Devise modifiee ou taux manuel fourni
    S->>X: get_rate(currency, manual_rate)
    X-->>S: taux, date, source
  end
  S->>P: BEGIN, SELECT groupe FOR UPDATE
  S->>P: Verifier droits (auteur, payeur ou createur)
  alt Droits insuffisants
    S-->>W: 403, transaction annulee
  end
  S->>S: convert_to_dzd() et compute_shares()
  alt Donnees incoherentes
    S-->>W: 422, transaction annulee
  end
  S->>P: UPDATE depense, replace_shares(), COMMIT
  S-->>R: Expense
  R-->>W: 200 OK
  W->>R: GET /api/groups/{id}
  R-->>W: soldes et plan recalcules
```

## 4. États-transitions : un règlement

Source : `services/settlement_rules.py`.

```mermaid
stateDiagram-v2
  [*] --> PROPOSE : proposer [0 < montant <= dette disponible]
  PROPOSE --> CONFIRME : confirmer [acteur != débiteur et (acteur = bénéficiaire ou créateur) et montant <= dette]
  PROPOSE --> ANNULE : annuler [acteur = débiteur, bénéficiaire, auteur ou créateur]
  CONFIRME --> [*]
  ANNULE --> [*]

  note right of PROPOSE
    Ne modifie aucun solde,
    mais réserve son montant.
  end note
  note right of CONFIRME
    Modifie les soldes.
    État final : toute transition renvoie 409.
  end note
```

## 5. Activité : simplifier les dettes

Source : `services/debt_simplifier.py`.

```mermaid
flowchart TD
  A([Début]) --> B["Soldes nets = payé - parts + versé - reçu<br/>règlements CONFIRME seulement"]
  B --> C{"Somme des soldes = 0 ?"}
  C -- non --> E([Erreur : données incohérentes])
  C -- oui --> D[Écarter les soldes nuls]
  D --> G["Régler les paires opposées : -a et +a"]
  G --> H{"12 soldes restants ou moins ?"}
  H -- oui --> I["Programmation dynamique :<br/>maximum de sous-groupes de somme nulle"]
  H -- non --> J["Un seul groupe<br/>is_optimal = faux"]
  I --> K{"Reste-t-il un groupe à régler ?"}
  J --> K
  K -- non --> Z([Plan trié par montant])
  K -- oui --> L["Plus gros débiteur vers plus gros créditeur<br/>montant = minimum des deux"]
  L --> M{"Groupe soldé ?"}
  M -- non --> L
  M -- oui --> K
```

## 6. Déploiement

Architecture **cible**, décrite par `render.yaml` et `DEPLOYMENT.md`.

```mermaid
flowchart LR
  subgraph C["Appareil de l'utilisateur"]
    N["Navigateur<br/>application React"]
  end
  subgraph V["Vercel"]
    FE["Fichiers statiques<br/>frontend/dist"]
  end
  subgraph R["Render, plan gratuit"]
    API["Uvicorn + FastAPI<br/>routes, services, repositories"]
  end
  subgraph D["Neon"]
    DB[("PostgreSQL")]
  end
  FX["API Frankfurter v2"]

  N -- "HTTPS : chargement" --> FE
  N -- "HTTPS : REST JSON + JWT" --> API
  API -- "TLS : protocole PostgreSQL" --> DB
  API -- "HTTPS : GET, 4 s" --> FX
```
