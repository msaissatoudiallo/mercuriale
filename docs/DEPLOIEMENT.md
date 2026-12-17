# Déploiement (ticket #9)

## Liens

| Quoi | Adresse |
|---|---|
| Application (écrans) | https://mercuriale.onrender.com |
| Serveur (API) | https://mercuriale-api.onrender.com/health et `/docs` |

Les deux sont déployés depuis la branche `dev` et se mettent à jour **automatiquement** à chaque fusion dans `dev`. La version finale, depuis `main`, se fera avec le #32.

## Hébergeurs comparés

Contraintes décidées avec les CMO le 16/12 : **gratuit**, serveurs **en Europe** si possible (RGPD), un serveur **Python (FastAPI)** et des écrans **Vue.js**.

| | Render | Railway | Vercel |
|---|---|---|---|
| Gratuit | ✅ oui | ❌ non, payant (quelques € par mois) | ✅ oui |
| Serveur Python qui tourne en continu | ✅ oui | ✅ oui | ⚠️ seulement en « fonctions » courtes, pas fait pour un serveur FastAPI complet |
| Écrans Vue.js | ✅ oui (Static Site) | ✅ oui | ✅ oui, très bon |
| Région en Europe | ✅ Francfort | ✅ oui | ⚠️ à régler fonction par fonction |
| Relié à GitHub (mise à jour automatique) | ✅ | ✅ | ✅ |
| Cité en cours | ✅ Hakim (« gratuit ») | ✅ Hakim (son préféré) | ✅ les CMO |

## Choix : Render

C'est le seul des trois qui coche tout : **gratuit**, **en Europe (Francfort)**, il fait tourner notre **serveur Python** et affiche nos **écrans**, au même endroit.

**Limite connue :** en gratuit, le serveur se met **en veille après 15 minutes** sans visite ; le premier appel prend alors environ 50 secondes, puis tout redevient rapide. Pour la démo : ouvrir l'application une minute avant. Si ça gêne, on peut passer sur l'offre payante de Render ou sur Railway sans changer le code.

## Réglages sur Render

**Serveur** (`mercuriale-api`, Web Service, plan Free, région Frankfurt) :
- Branche : `dev` · Dossier : `backend`
- Construction : `pip install -r requirements.txt`
- Lancement : `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Vérification de santé : `/health`

**Écrans** (`mercuriale`, Static Site) :
- Branche : `dev` · Dossier : `frontend`
- Construction : `npm ci && npm run build`
- Dossier publié : `dist`

## Variables d'environnement

Elles sont réglées **dans Render** (onglet Environment), **jamais dans le code** (règle de Hakim : une clé sur le dépôt, c'est 0).

| Variable | Où | Rôle |
|---|---|---|
| `PYTHON_VERSION` | serveur | version de Python (3.13.1) |
| `FRONTEND_URL` | serveur | adresse des écrans, autorisée à parler au serveur (CORS, #8) : `https://mercuriale.onrender.com`, sans barre finale. Plusieurs adresses possibles, séparées par des virgules |
| `NODE_VERSION` | écrans | version de Node (22) |
| `VITE_API_URL` | écrans | adresse du serveur, pour afficher « API OK » (#8) : `https://mercuriale-api.onrender.com`. Pas un secret, mais visible par tous dans le navigateur : jamais de clé dans une variable `VITE_`. Elle est lue au moment de la construction : après l'avoir ajoutée, relancer un déploiement des écrans |
| `SUPABASE_URL`, `SUPABASE_KEY`, `GEMINI_API_KEY` | serveur | à ajouter quand le code s'en servira (#18, #19), jamais avec « Add from .env » |
