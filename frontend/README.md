# Frontend

Application Vue.js : les écrans Aujourd'hui, Scanner et Mes prix.

État actuel : squelette qui démarre, avec une page d'accueil « Mercuriale » et le design « Lumière de four » de la démo des CMO (polices et couleurs). Les écrans arrivent avec les prochains tickets.

## Prérequis

- **Node.js 22.12 ou plus** (exigé par Vite). Vérifier avec `node --version`.
- npm, installé avec Node.

## Lancer le front en local

À faire une seule fois, depuis le dossier `frontend/` :

```bash
npm install
```

Démarrer le serveur de développement :

```bash
npm run dev
```

Puis ouvrir http://localhost:5173 : la page affiche « Mercuriale ». Arrêter le serveur : `Ctrl + C`.

Construire la version à mettre en ligne (dossier `dist/`, jamais envoyé sur GitHub) :

```bash
npm run build
```

## Connexion au serveur (ticket #8)

Pour que les écrans vérifient que le serveur FastAPI répond, copier le modèle, depuis le dossier `frontend/` :

```bash
cp .env.example .env
```

Puis lancer le serveur (voir `backend/README.md`) et relancer `npm run dev`. Le bandeau noir du haut affiche :

| Bandeau | Signification |
|---|---|
| point vert, « API OK » | le serveur répond à `/health` |
| point orange, « Connexion au serveur… » ou « Réveil du serveur… » | appel en cours (en ligne, Render met jusqu'à une minute à réveiller un serveur en veille) |
| point rouge, « Serveur injoignable » et un bouton « Réessayer » | le serveur ne répond pas : il est arrêté, l'adresse est fausse, ou l'adresse des écrans manque dans `FRONTEND_URL` côté serveur |

Les écrans gardent les données de démonstration tant que les routes du serveur (#19, #31) n'existent pas : régler `VITE_API_URL` ne coupe pas la démo.

`VITE_API_URL` n'est pas un secret, mais elle est visible par tous dans le navigateur : ne jamais mettre de clé dans une variable `VITE_`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `index.html` | Page de départ, dans laquelle Vue affiche l'application |
| `src/main.js` | Démarre l'application, charge les polices et les styles |
| `src/App.vue` | Composant principal (la page d'accueil pour l'instant) |
| `src/style.css` | Design « Lumière de four » repris de la démo des CMO |
| `vite.config.js` | Configuration de Vite |
| `package.json`, `package-lock.json` | Dépendances, avec leurs versions exactes |

## Design

Les couleurs et les polices viennent de la démo des CMO (https://mercuriale-demo.vercel.app) et ne doivent pas changer. Chaque couleur a un seul sens : framboise = hausse, pistache = économie, ambre = à vérifier, rouge = suspect, ardoise = information.

Les polices (Bricolage Grotesque, Figtree, DM Mono) sont installées avec npm et hébergées avec l'application : aucun appel à Google Fonts, donc aucune adresse IP de visiteur envoyée à Google.

## Piège Windows

Si `npm run dev` affiche « n'est pas reconnu en tant que commande interne » (ou « is not recognized »), vérifier que le chemin du dossier ne contient pas de `&`. Windows le lit comme un séparateur de commandes et coupe le chemin en deux. Renommer le dossier règle le problème.
