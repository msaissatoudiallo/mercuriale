"""Choix du client d'IA à partir de la configuration (ticket #18).

Ce module fait le lien entre le .env et les clients écrits pour le benchmark
(#23, Audrey) : il lit IA_FOURNISSEUR et IA_MODELE (via config.py), va
chercher la clé du fournisseur choisi, et crée le bon client.

Pourquoi un module à part : AgentLecture ne doit pas savoir quel fournisseur
il utilise (on lui donne un client). Le choix se fait donc une seule fois,
ici, et le reste du code appelle simplement creer_client().

Utilisation :
    from agents.choix_client import creer_client
    from agents.agent_lecture import AgentLecture
    agent = AgentLecture(creer_client())
"""

import importlib
import os

from config import IA_FOURNISSEUR, IA_MODELE, IA_MODELES_SECOURS, IA_RESOLUTION_IMAGE  # charge aussi le .env (load_dotenv)

from .agent import ClientIA, ErreurAgent

# Pour chaque fournisseur : (module du client, nom de la classe, variable de la clé).
# Choix : un tableau plutôt qu'une suite de « if », pour qu'ajouter un
# fournisseur tienne en une ligne, sans toucher à la fonction.
FOURNISSEURS: dict[str, tuple[str, str, str]] = {
    "gemini": ("client_gemini", "ClientGemini", "GEMINI_API_KEY"),
    "groq": ("client_groq", "ClientGroq", "GROQ_API_KEY"),
    "mistral": ("client_mistral", "ClientMistral", "MISTRAL_API_KEY"),
}

# Texte laissé dans .env.example à la place d'une vraie clé : on le refuse
# avec un message clair, plutôt que de laisser l'IA répondre « clé invalide ».
CLE_EXEMPLE = "VOTRE_CLE_ICI"


def creer_client(fournisseur: str | None = None, modele: str | None = None,
                 environnement: dict | None = None) -> ClientIA:
    """Crée le client d'IA choisi dans la configuration.

    Paramètres (tous facultatifs : par défaut, on suit le .env) :
        fournisseur : "gemini", "groq" ou "mistral" (défaut : IA_FOURNISSEUR).
        modele : nom du modèle (défaut : IA_MODELE, sinon celui du client).
        environnement : où lire la clé (défaut : les variables d'environnement).
            Choix : paramètre ajouté pour les tests, qui donnent une fausse
            clé sans toucher au vrai .env.
    Retourne :
        Un client prêt à l'emploi, à donner à AgentLecture.
    Lève :
        ErreurAgent si le fournisseur est inconnu, si sa clé manque, ou si
        sa bibliothèque n'est pas installée. Le message dit quoi corriger.
    """
    fournisseur = (fournisseur or IA_FOURNISSEUR).strip().lower()
    modele = modele or IA_MODELE
    environnement = os.environ if environnement is None else environnement

    if fournisseur not in FOURNISSEURS:
        raise ErreurAgent(
            f"Fournisseur d'IA inconnu : « {fournisseur} ». "
            f"Valeurs possibles pour IA_FOURNISSEUR : {', '.join(FOURNISSEURS)}."
        )
    nom_module, nom_classe, variable_cle = FOURNISSEURS[fournisseur]

    # La clé est vérifiée AVANT d'importer la bibliothèque : l'erreur la plus
    # fréquente (clé oubliée) donne ainsi le message le plus utile.
    cle = (environnement.get(variable_cle) or "").strip()
    if not cle or cle == CLE_EXEMPLE:
        raise ErreurAgent(
            f"Clé manquante : ajoutez {variable_cle}=... dans le fichier .env "
            f"à la racine du dépôt (ou dans les variables de Render)."
        )

    # Choix : import au dernier moment (importlib) plutôt qu'en haut du
    # fichier. Seule la bibliothèque du fournisseur choisi est nécessaire :
    # sur Render, groq et mistralai ne sont pas installés (#23), et le
    # serveur ne doit pas planter pour autant.
    try:
        module = importlib.import_module(f".{nom_module}", __package__)
    except ImportError as exc:
        raise ErreurAgent(
            f"Bibliothèque manquante pour {fournisseur} ({exc.name}). "
            f"Gemini : pip install -r backend/requirements.txt ; "
            f"Groq et Mistral : pip install -r backend/requirements-benchmark.txt."
        ) from exc
    classe = getattr(module, nom_classe)

    # Choix : on ne passe le modèle que s'il est réglé. Sinon le client garde
    # sa valeur par défaut, écrite par Audrey après le benchmark.
    reglages = {"modele": modele} if modele else {}
    # Seul le client Gemini a des modèles de secours (#19) et règle la
    # résolution de l'image (suite du #18)
    if fournisseur == "gemini" and IA_MODELES_SECOURS is not None:
        reglages["modeles_secours"] = IA_MODELES_SECOURS
    if fournisseur == "gemini" and IA_RESOLUTION_IMAGE:
        reglages["resolution_image"] = IA_RESOLUTION_IMAGE
    return classe(cle, **reglages)
