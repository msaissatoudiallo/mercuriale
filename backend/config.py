"""Configuration du backend Mercuriale : lecture des variables d'environnement.

Règle du projet : aucune clé ni aucun mot de passe dans le code. Les valeurs
sensibles vivent dans le fichier .env (ignoré par git) ; le modèle sans vraie
valeur est .env.example, à la racine du dépôt.

Ce module est volontairement minimal pour le ticket #6 : il ne lit que
l'adresse du front. Les clés (Gemini, Supabase) seront ajoutées avec les
tickets qui en ont besoin.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Choix : chemin calculé depuis l'emplacement de ce fichier (backend/config.py),
# pas depuis le dossier où on lance le serveur. Ainsi le .env à la racine du
# dépôt est trouvé que l'on démarre uvicorn depuis backend/ ou depuis ailleurs.
CHEMIN_ENV = Path(__file__).resolve().parent.parent / ".env"

# Choix : load_dotenv ne remplace pas une variable déjà définie dans
# l'environnement. Sur le serveur de déploiement, les variables viennent de
# l'hébergeur et le fichier .env n'existe pas : cet appel ne fait alors rien.
load_dotenv(CHEMIN_ENV)

# Adresse du front autorisée à appeler l'API (CORS, utilisé au ticket #8).
# Choix : valeur par défaut = le serveur Vite local, pour que le projet démarre
# sans .env. Ce n'est pas un secret, contrairement aux clés d'API.
FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
