"""Point d'entrée du backend Mercuriale (API FastAPI).

Ce fichier crée l'application et expose la route /health. C'est le squelette
du ticket #6 : il prouve que le serveur démarre et répond, avant d'y ajouter
la lecture des documents, les calculs et les alertes.

Lancer le serveur (depuis le dossier backend/) :
    uvicorn main:app --reload --port 8000
"""

from fastapi import FastAPI

# Choix : un titre et une description explicites. FastAPI les affiche dans la
# documentation automatique (/docs), que le ticket #6 demande de rendre visible.
app = FastAPI(
    title="Mercuriale API",
    description="Surveillance des prix d'achat d'une boulangerie artisanale.",
    version="0.1.0",
)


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
