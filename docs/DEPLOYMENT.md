# Déploiement gratuit

Ordre conseillé : base, API, puis frontend. **Ces étapes n'ont pas encore été exécutées : elles demandent vos comptes.**

## 1. PostgreSQL sur Neon

1. Créer un projet sur [neon.tech](https://neon.tech).
2. Copier l'URL de connexion **directe** (sans `-pooler`). Elle ressemble à `postgresql://user:motdepasse@ep-xxx.neon.tech/neondb?sslmode=require`.
3. Ne jamais la mettre dans Git.

## 2. API sur Render

1. Pousser le dépôt sur GitHub.
2. Sur [render.com](https://render.com) : **New > Blueprint**, puis choisir le dépôt. Render lit `render.yaml`.
3. Saisir les valeurs demandées :
   - `DATABASE_URL` : l'URL Neon ;
   - `ALLOWED_ORIGINS` : `http://localhost:5173` pour l'instant.
4. Attendre la fin du déploiement, puis vérifier :
   - `https://VOTRE-API.onrender.com/health` renvoie `{"status":"ok",...}` ;
   - `/health/ready` confirme l'accès à la base ;
   - `/docs` affiche la documentation.

Au démarrage, Render applique les migrations et crée les données de démonstration si la base est vide.

## 3. Frontend sur Vercel

1. Sur [vercel.com](https://vercel.com) : **Add New > Project**, puis choisir le dépôt.
2. **Root Directory** : `frontend`. Vercel reconnaît Vite.
3. Variable d'environnement : `VITE_API_URL` = l'URL Render, sans `/` final.
4. Déployer et copier l'URL obtenue.

## 4. Relier les deux

Dans Render, mettre l'URL Vercel exacte dans `ALLOWED_ORIGINS` (sans `/` final), puis enregistrer. Compléter ensuite les liens du README.

## Variables d'environnement

| Variable | Où | Obligatoire | Rôle |
|---|---|---|---|
| `DATABASE_URL` | Render | oui | Connexion PostgreSQL |
| `JWT_SECRET` | Render | oui | Signature des tokens, 32 caractères minimum (générée par le Blueprint) |
| `ALLOWED_ORIGINS` | Render | oui | URL du frontend, séparées par des virgules |
| `JWT_EXPIRE_HOURS` | Render | non | Durée d'une session, 24 par défaut |
| `FRANKFURTER_API_URL` | Render | non | API de change |
| `VITE_API_URL` | Vercel | oui | URL de l'API, lue **au moment du build** |

## Vérifier avant la soutenance

- [ ] Se connecter avec `amine@colocdz.dz`.
- [ ] Ajouter une dépense de 10 EUR : la source doit être « Frankfurter, en direct ».
- [ ] Redéployer l'API : les données sont toujours là.
- [ ] Ouvrir `/health` quelques minutes avant de passer, pour réveiller le serveur.

## En cas de problème

| Symptôme | Cause probable |
|---|---|
| « Impossible de joindre le serveur » | `VITE_API_URL` absente ou fausse (redéployer après correction), ou `ALLOWED_ORIGINS` différente de l'URL Vercel |
| L'API ne démarre pas, erreur `jwt_secret` | `JWT_SECRET` manquant ou trop court |
| Erreur 503 « Base de données » | `DATABASE_URL` incorrecte ou base Neon en veille : réessayer |
