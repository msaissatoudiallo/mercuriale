"""Routes de l'import des documents (ticket #19).

- POST /documents/facture et POST /documents/devis : les deux tunnels,
  un par bouton de l'écran Scanner (décision prise avec les CMO le 16/12) ;
- GET  /documents          : les documents en attente (écran Aujourd'hui) ;
- GET  /documents/{id}     : où en est un document (l'écran repose la question
  pendant la lecture) ;
- POST /documents/{id}/type       : confirmer l'autre type, sans relecture ;
- POST /documents/{id}/validation : valider (avec corrections) ou refuser.

Choix : ce fichier traduit seulement les demandes et les erreurs du web, comme
routes_alertes.py (#31). Les règles sont dans documents.py, testables sans
serveur.

Choix : le fichier arrive tel quel dans le corps de la demande (le navigateur
envoie directement la photo), et non en « formulaire » (multipart). Cela évite
une dépendance de plus (python-multipart), pour un seul fichier par envoi.
"""

import logging
from datetime import date
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel

import alertes
import documents
from agents.agent import ErreurAgent
from agents.agent_lecture import TAILLE_MAX, AgentLecture
from agents.agent_redaction import AgentRedaction
from agents.choix_client import creer_client
from base_donnees import BaseDonnees, ErreurBase
from routes_alertes import base_ou_503

journal = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])


def client_ia_ou_none():
    """Le client d'IA du .env, ou None s'il n'est pas réglé (clé manquante).

    Choix : une fonction à part, pour que les tests la remplacent par un faux
    client (FastAPI « dependency_overrides »), sans clé ni internet.
    """
    try:
        return creer_client()
    except ErreurAgent as erreur:
        # Choix (remarque de Jane, PR #60) : la route ne dit au boulanger que
        # « pas encore réglée », sans détail technique. La vraie cause (clé
        # manquante, IA_RESOLUTION_IMAGE mal écrite...) va dans le journal du
        # serveur (logs de Render), pour qu'on sache quoi corriger.
        journal.warning("Client d'IA non créé : %s", erreur)
        return None


def client_ia_ou_503(client=Depends(client_ia_ou_none)):
    """Le client d'IA, ou l'erreur 503 : sans IA, on ne peut pas lire de document."""
    if client is None:
        raise HTTPException(503, "La lecture des documents n'est pas encore réglée sur le serveur (clé de l'IA).")
    return client


class DemandeDate(BaseModel):
    """La date imprimée sur le document, corrigée par le boulanger (AAAA-MM-JJ, sinon erreur 422)."""

    date_document: date


class DemandeType(BaseModel):
    """Le type confirmé par le boulanger."""

    type_document: Literal["facture", "devis"]


class DemandeValidation(BaseModel):
    """Ce que l'écran Valider envoie (actions.js, envoyerValidation)."""

    reponse: Literal["valider", "refuser"]
    corrections: list[dict] | None = None
    date_document: str | None = None


def traduire(erreur: Exception) -> HTTPException:
    """Les erreurs de documents.py, en réponses web claires pour l'écran."""
    if isinstance(erreur, documents.DocumentInconnu):
        return HTTPException(404, "Ce document n'existe pas.")
    if isinstance(erreur, documents.DejaTraite):
        return HTTPException(409, "Ce document a déjà été traité, ou sa lecture n'est pas terminée.")
    if isinstance(erreur, documents.FichierRefuse):
        return HTTPException(400, str(erreur))
    if isinstance(erreur, documents.DocumentVide):
        # 422 : la demande est comprise, mais il n'y a rien à enregistrer.
        # Relecture d'Aïssatou (PR #83) : « aucune ligne » arrive aussi quand le
        # boulanger a lui-même ignoré toutes les lignes (facture de livraison
        # seule) : on ne dit donc pas à coup sûr que la photo est floue.
        return HTTPException(422, "Aucun prix à enregistrer sur ce document : refusez-le, "
                                  "ou renvoyez une photo plus nette si la lecture a échoué.")
    if isinstance(erreur, documents.PlusAncienEnAttente):
        # 423 (« verrouillé ») et pas 409 : l'écran lit 409 comme « déjà traité »
        return HTTPException(423, str(erreur))
    return HTTPException(503, str(erreur))  # ErreurBase


@router.post("/{type_annonce}", status_code=202)
async def envoyer(type_annonce: Literal["facture", "devis"], request: Request, taches: BackgroundTasks,
                  fournisseur: str | None = None, nom_fichier: str | None = None,
                  base: BaseDonnees = Depends(base_ou_503), client=Depends(client_ia_ou_503)) -> dict:
    """Reçoit le document et lance sa lecture. Répond tout de suite (202 = « accepté »).

    L'écran demande ensuite GET /documents/{id} pour savoir où en est la lecture.
    """
    # Choix : refuser un fichier trop gros AVANT de le lire en mémoire
    if int(request.headers.get("content-length") or 0) > TAILLE_MAX:
        raise HTTPException(413, "Le fichier est trop lourd (10 Mo au maximum).")
    contenu = await request.body()
    try:
        documents.verifier_fichier(contenu)
        document = documents.enregistrer_envoi(base, type_annonce, nom_fichier, fournisseur)
    except (documents.FichierRefuse, ErreurBase) as erreur:
        raise traduire(erreur) from erreur
    # La lecture se fait après la réponse : le boulanger n'attend pas l'IA
    taches.add_task(documents.lire_document, base, document["id"], contenu, AgentLecture(client))
    return {"id": document["id"], "etat": "lecture"}


@router.get("")
def a_traiter(base: BaseDonnees = Depends(base_ou_503)) -> dict:
    """Les documents en attente : en lecture, à valider, ou en erreur."""
    try:
        return {"documents": documents.documents_a_traiter(base)}
    except ErreurBase as erreur:
        raise traduire(erreur) from erreur


@router.get("/{document_id}")
def suivre(document_id: int, base: BaseDonnees = Depends(base_ou_503)) -> dict:
    """Où en est un document : lecture, à valider, type à confirmer, doublon, erreur."""
    try:
        return documents.fiche_document(documents.document_de_la_boulangerie(base, document_id))
    except (documents.DocumentInconnu, ErreurBase) as erreur:
        raise traduire(erreur) from erreur


@router.post("/{document_id}/date")
def corriger_date(document_id: int, demande: DemandeDate, base: BaseDonnees = Depends(base_ou_503)) -> dict:
    """Le boulanger corrige la date : enregistrée tout de suite, l'ordre de validation est recalculé."""
    try:
        return documents.corriger_date(base, document_id, demande.date_document)
    except (documents.DocumentInconnu, documents.DejaTraite, ErreurBase) as erreur:
        raise traduire(erreur) from erreur


@router.post("/{document_id}/type")
def confirmer_type(document_id: int, demande: DemandeType, base: BaseDonnees = Depends(base_ou_503)) -> dict:
    """Le boulanger confirme l'autre type : les calculs sont refaits, sans relire."""
    try:
        return documents.changer_type(base, document_id, demande.type_document)
    except (documents.DocumentInconnu, documents.DejaTraite, ErreurBase) as erreur:
        raise traduire(erreur) from erreur


@router.post("/{document_id}/validation")
def valider(document_id: int, demande: DemandeValidation, taches: BackgroundTasks,
            base: BaseDonnees = Depends(base_ou_503), client=Depends(client_ia_ou_none)) -> dict:
    """Valide (prix enregistrés, alertes créées) ou refuse le document.

    Choix (relecture d'Aïssatou, PR #57) : le boulanger n'attend jamais l'IA.
    Les alertes sont créées tout de suite avec les textes modèles du #31 ; si
    une IA est réglée, elle rédige ensuite en arrière-plan, et ses textes
    remplacent les modèles s'ils passent le contrôle des chiffres.
    """
    try:
        resultat, facture = documents.valider_document(base, document_id, demande.reponse,
                                                       demande.corrections, demande.date_document)
    except (documents.DocumentInconnu, documents.DejaTraite, documents.PlusAncienEnAttente,
            documents.DocumentVide, ErreurBase) as erreur:
        raise traduire(erreur) from erreur
    if facture and client is not None:
        taches.add_task(alertes.rediger_alertes, base, facture["boulangerie"], facture, AgentRedaction(client))
    return resultat
