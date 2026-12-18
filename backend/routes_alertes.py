"""Routes des alertes et des décisions (ticket #31).

- GET  /alertes   : ce que l'écran Aujourd'hui affiche ;
- POST /decisions : le choix du boulanger sur une alerte ;
- POST /decisions/{alerte_id}/annulation : le bouton « Annuler » juste après ;
- POST /decisions/{alerte_id}/message-envoye : le message de négociation est parti.

Choix : POST et pas DELETE pour l'annulation, car le serveur n'autorise que
GET et POST depuis les écrans (CORS, main.py).

Choix : ce fichier traduit seulement les demandes et les erreurs du web. Les
règles sont dans alertes.py, pour pouvoir les tester sans serveur.
"""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from alertes import (AlerteInconnue, DejaDecidee, SansDecision, annuler_decision, donnees_alertes,
                     enregistrer_decision, noter_message_envoye)
from base_donnees import BaseDonnees, ErreurBase, obtenir_base
from marche import Marche, obtenir_marche

router = APIRouter(tags=["Alertes et décisions"])


def base_ou_503() -> BaseDonnees:
    """La base, ou l'erreur 503 (« service indisponible ») si elle n'est pas réglée."""
    try:
        return obtenir_base()
    except ErreurBase as erreur:
        raise HTTPException(503, str(erreur)) from erreur


def marche_du_jour() -> Marche:
    """Le marché INSEE (#64), gardé une journée. Remplacé dans les tests, pour tourner sans internet."""
    return obtenir_marche()


# Les erreurs des règles, traduites une seule fois en réponses web (DRY, relecture #75)
ERREURS = {
    AlerteInconnue: (404, "Cette alerte n'existe pas."),
    DejaDecidee: (409, "Vous avez déjà décidé pour cette alerte. Utilisez « Changer d'avis »."),
    SansDecision: (409, "Aucune négociation n'est notée pour cette alerte."),
}


def traduire(erreur: Exception) -> HTTPException:
    """Une erreur de alertes.py, en réponse web claire ; la base en panne donne 503."""
    for type_erreur, (code, message) in ERREURS.items():
        if isinstance(erreur, type_erreur):
            return HTTPException(code, message)
    return HTTPException(503, str(erreur))  # ErreurBase


class DemandeDecision(BaseModel):
    """Ce que l'écran envoie. FastAPI refuse tout seul un choix inconnu (erreur 422)."""

    alerte_id: int = Field(gt=0)
    choix: Literal["Négocier", "Changer de fournisseur", "Garder"]
    # Vrai seulement depuis le bouton « Changer d'avis »
    changer: bool = False


@router.get("/alertes")
def lire_alertes(base: BaseDonnees = Depends(base_ou_503), marche: Marche = Depends(marche_du_jour)) -> dict:
    """Les alertes à décider, les hausses de la semaine et les dernières décisions, avec le marché."""
    try:
        return donnees_alertes(base, marche=marche)
    except ErreurBase as erreur:
        raise traduire(erreur) from erreur


@router.post("/decisions")
def decider(demande: DemandeDecision, base: BaseDonnees = Depends(base_ou_503)) -> dict:
    """Enregistre le choix du boulanger. Rien n'est envoyé au fournisseur."""
    try:
        d = enregistrer_decision(base, demande.alerte_id, demande.choix, demande.changer)
    except (AlerteInconnue, DejaDecidee, ErreurBase) as erreur:
        raise traduire(erreur) from erreur
    return {"decision_id": d["id"], "alerte_id": d["alerte_id"], "choix": d["choix"], "date": str(d["date"])[:10]}


@router.post("/decisions/{alerte_id}/annulation")
def annuler(alerte_id: int, base: BaseDonnees = Depends(base_ou_503)) -> dict:
    """Annule la décision : l'alerte revient dans « À décider »."""
    try:
        annuler_decision(base, alerte_id)
    except (AlerteInconnue, ErreurBase) as erreur:
        raise traduire(erreur) from erreur
    return {"alerte_id": alerte_id, "annulee": True}


@router.post("/decisions/{alerte_id}/message-envoye")
def message_envoye(alerte_id: int, base: BaseDonnees = Depends(base_ou_503)) -> dict:
    """Note la date d'envoi du message de négociation. Rien n'est envoyé par Mercuriale."""
    try:
        d = noter_message_envoye(base, alerte_id)
    except (AlerteInconnue, SansDecision, ErreurBase) as erreur:
        raise traduire(erreur) from erreur
    return {"alerte_id": alerte_id, "message_envoye_le": d["message_envoye_le"]}
