"""Route de l'écran Historique, onglets Factures et Devis (ticket #67).

- GET /historique : les documents validés, avec ce qui a été enregistré.

Choix : comme routes_prix.py, ce fichier traduit seulement la demande et les
erreurs du web. Les règles sont dans historique.py.
"""

from fastapi import APIRouter, Depends, HTTPException

from base_donnees import BaseDonnees, ErreurBase
from historique import donnees_historique
from routes_alertes import base_ou_503

router = APIRouter(tags=["Historique"])


@router.get("/historique")
def lire_historique(base: BaseDonnees = Depends(base_ou_503)) -> dict:
    """Les 100 derniers documents validés (factures et devis), du plus récent au plus ancien."""
    try:
        return donnees_historique(base)
    except ErreurBase as erreur:
        raise HTTPException(503, str(erreur)) from erreur
