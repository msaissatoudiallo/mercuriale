"""Configuration du backend Mercuriale : lecture des variables d'environnement.

Règle du projet : aucune clé ni aucun mot de passe dans le code. Les valeurs
sensibles vivent dans le fichier .env (ignoré par git) ; le modèle sans vraie
valeur est .env.example, à la racine du dépôt.

Ce module est volontairement minimal : il lit l'adresse du front (ticket #6),
la transforme en liste d'adresses autorisées pour le CORS (ticket #8), et
lit le choix de l'IA de lecture (ticket #18). Les clés d'IA ne sont pas
gardées ici : agents/choix_client.py lit seulement celle du fournisseur
choisi, au moment où il en a besoin.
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
# Plusieurs adresses sont possibles, séparées par des virgules
# (ex. « http://localhost:5173,https://mercuriale.onrender.com »).
FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")


def origines_autorisees(valeur: str) -> list[str]:
    """Transforme le texte de FRONTEND_URL en liste d'adresses pour le CORS.

    Pourquoi une liste : le même serveur doit accepter les écrans lancés en
    local (npm run dev) et les écrans en ligne sur Render, sans changer le code.

    Choix de nettoyage :
    - on retire les espaces autour de chaque adresse (« a, b » marche aussi) ;
    - on retire la barre finale (« https://site.com/ » devient
      « https://site.com ») : le navigateur envoie l'origine sans barre finale,
      et une barre en trop ferait refuser la demande sans message clair ;
    - on ignore les morceaux vides (virgule en trop à la fin).

    Paramètre :
        valeur : le texte lu dans FRONTEND_URL.
    Retourne :
        La liste des adresses autorisées, par exemple ["http://localhost:5173"].
    """
    return [adresse.strip().rstrip("/") for adresse in valeur.split(",") if adresse.strip()]


# La liste prête à l'emploi, calculée une seule fois au démarrage du serveur.
ORIGINES_AUTORISEES: list[str] = origines_autorisees(FRONTEND_URL)


# IA de lecture des documents (ticket #18).
# Choix : le fournisseur et le modèle se règlent dans le .env (ou dans les
# variables de Render), jamais dans le code. On peut ainsi changer de modèle
# (ex. quand Google en retire un) sans toucher au code.
# Valeur par défaut "gemini" : c'est le choix du benchmark (#23, docs/BENCHMARK_IA.md).
# .strip().lower() : « Gemini » ou « gemini  » marchent aussi (faute de frappe fréquente).
IA_FOURNISSEUR: str = os.getenv("IA_FOURNISSEUR", "gemini").strip().lower()

# Choix : vide par défaut. Un texte vide devient None, et chaque client garde
# alors son modèle par défaut (gemini-3.6-flash pour Gemini, voir client_gemini.py).
IA_MODELE: str | None = os.getenv("IA_MODELE", "").strip() or None

# Modèles de secours si le principal est saturé (#19), séparés par des virgules.
# Choix : None si la variable est absente (le client garde ses secours par
# défaut) ; une valeur vide (« IA_MODELES_SECOURS= ») les désactive.
_secours = os.getenv("IA_MODELES_SECOURS")
IA_MODELES_SECOURS: list[str] | None = (
    None if _secours is None else [m.strip() for m in _secours.split(",") if m.strip()]
)

# Résolution de l'image envoyée à Gemini (suite du #18) : "low", "medium" ou
# "high". Choix : vide par défaut = comportement de Google. Réglage de mesure :
# moins de détails peut accélérer la lecture, mais un chiffre peut être mal lu.
IA_RESOLUTION_IMAGE: str | None = os.getenv("IA_RESOLUTION_IMAGE", "").strip().lower() or None
