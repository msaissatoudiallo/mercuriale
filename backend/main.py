"""Point d'entrée du backend Mercuriale (API FastAPI).

Ce fichier crée l'application et expose la route /health. C'est le squelette
du ticket #6 : il prouve que le serveur démarre et répond, avant d'y ajouter
la lecture des documents, les calculs et les alertes.

Ticket #8 : ajoute la règle CORS, qui autorise les écrans Vue.js (servis à une
autre adresse que l'API) à appeler ce serveur.

Ticket #31 : ajoute les routes des alertes et des décisions (routes_alertes.py).

Ticket #19 : ajoute l'import des documents, facture ou devis (routes_documents.py),
et, au démarrage, marque en erreur les lectures interrompues par un redémarrage.

Lancer le serveur (depuis le dossier backend/) :
    uvicorn main:app --reload --port 8000
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import documents
from base_donnees import obtenir_base
from config import ORIGINES_AUTORISEES
from routes_prix import router as routes_prix
from routes_alertes import router as routes_alertes
from routes_documents import router as routes_documents
from routes_historique import router as routes_historique

journal = logging.getLogger("mercuriale")


@asynccontextmanager
async def demarrage(application: FastAPI):
    """Au démarrage du serveur : les lectures en cours ont été perdues (#19).

    Pourquoi (relecture d'Aïssatou, PR #57) : une lecture tourne dans le
    serveur, en arrière-plan. Après un redémarrage (nouveau déploiement sur
    Render, plantage), elle a disparu : on passe ces documents en erreur, pour
    que le boulanger sache tout de suite qu'il doit les renvoyer.

    Choix : le serveur démarre quoi qu'il arrive. Si la base n'est pas réglée
    ou ne répond pas, on le note dans le journal et on continue : le filet de
    secours des 10 minutes (documents.fiche_document) prendra le relais.
    """
    try:
        nombre = documents.marquer_lectures_interrompues(obtenir_base())
        if nombre:
            journal.warning("%s lecture(s) interrompue(s) passée(s) en erreur.", nombre)
    except Exception as erreur:  # le serveur doit démarrer même sans base
        journal.warning("Lectures interrompues non vérifiées (%s).", type(erreur).__name__)
    yield


# Choix : un titre et une description explicites. FastAPI les affiche dans la
# documentation automatique (/docs), que le ticket #6 demande de rendre visible.
app = FastAPI(
    title="Mercuriale API",
    description="Surveillance des prix d'achat d'une boulangerie artisanale.",
    version="0.1.0",
    lifespan=demarrage,
)

# CORS : par sécurité, un navigateur refuse qu'une page (ici les écrans, sur
# localhost:5173 ou mercuriale.onrender.com) lise la réponse d'un autre site
# (l'API, sur localhost:8000 ou mercuriale-api.onrender.com), sauf si ce
# serveur l'autorise. On autorise seulement nos propres écrans.
# Choix :
# - allow_origins : la liste lue dans FRONTEND_URL, jamais « * » (tout le
#   monde), pour qu'un autre site ne puisse pas se servir de notre API ;
# - allow_methods : GET (lire) et POST (envoyer un document, une décision),
#   les seules dont les écrans auront besoin ;
# - allow_headers : Content-Type, pour envoyer du JSON ;
# - allow_credentials=False : pas de cookie ni de connexion pour l'instant.
app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINES_AUTORISEES,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    allow_credentials=False,
)

# GET /prix (#58)
app.include_router(routes_prix)

# GET /alertes et POST /decisions (#31)
app.include_router(routes_alertes)

# Envoi, suivi, type et validation des documents (#19)
app.include_router(routes_documents)

# GET /historique : les factures et devis validés (#67)
app.include_router(routes_historique)


@app.get("/health")
def health() -> dict[str, str]:
    """Indique que le serveur est en vie.

    Pourquoi cette route : elle ne calcule rien et n'appelle aucun service
    externe, donc si elle répond, c'est que Python, FastAPI et le serveur
    fonctionnent. Le front (ticket #8) et l'hébergeur (ticket #9) s'en servent
    pour vérifier que l'API est joignable.

    Retourne :
        Un dictionnaire {"status": "ok"}, converti en JSON par FastAPI.
    """
    return {"status": "ok"}
