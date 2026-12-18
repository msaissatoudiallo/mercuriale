"""Route de l'écran Mes prix (ticket #58).

- GET /prix : le dernier prix payé de chaque produit, face au marché INSEE (#64).

Choix : comme routes_alertes.py (#31), ce fichier traduit seulement la demande
et les erreurs du web. Les règles sont dans prix.py.
"""

from fastapi import APIRouter, Depends, HTTPException

from base_donnees import BaseDonnees, ErreurBase
from marche import Marche
from prix import donnees_prix
from routes_alertes import base_ou_503, marche_du_jour

router = APIRouter(tags=["Mes prix"])


@router.get("/prix")
def lire_prix(base: BaseDonnees = Depends(base_ou_503), marche: Marche = Depends(marche_du_jour)) -> dict:
    """Le dernier prix payé par produit, sa variation, et un fournisseur moins cher s'il y en a un."""
    try:
        return donnees_prix(base, marche=marche)
    except ErreurBase as erreur:
        raise HTTPException(503, str(erreur)) from erreur
