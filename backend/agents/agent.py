"""Classe mère des agents IA de Mercuriale (règle de Hakim, 16/12).

Chaque agent concret (un par fournisseur d'IA) hérite de cette classe et
implémente `_appeler_modele`. La classe mère porte tout ce qui est commun :
lecture du prompt, encodage des images, mesure du temps, et le format
attendu en sortie (toujours du JSON, jamais du texte libre).

Règle du projet : l'IA lit, elle ne calcule jamais. Cette classe ne renvoie
que ce que le modèle a lu ; les calculs (prix au kilo, alertes) sont dans
backend/calculs.py.
"""

import base64
import json
import time
from pathlib import Path

DOSSIER_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


class Agent:
    """Connexion à un fournisseur d'IA et utilitaires communs aux agents."""

    nom_fournisseur = "inconnu"
    modele = "inconnu"

    def __init__(self, cle_api: str):
        if not cle_api:
            raise ValueError(f"Clé API manquante pour {self.nom_fournisseur} (voir .env)")
        self.cle_api = cle_api

    @staticmethod
    def lire_prompt(nom_fichier: str) -> str:
        """Charge un prompt depuis backend/prompts/<nom_fichier> (jamais écrit dans le code)."""
        chemin = DOSSIER_PROMPTS / nom_fichier
        return chemin.read_text(encoding="utf-8")

    @staticmethod
    def encoder_image_base64(chemin_image: str) -> tuple[str, str]:
        """Renvoie (données base64, type mime) d'un fichier image ou PDF."""
        chemin = Path(chemin_image)
        données = base64.b64encode(chemin.read_bytes()).decode("ascii")
        type_mime = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".pdf": "application/pdf",
        }.get(chemin.suffix.lower(), "application/octet-stream")
        return données, type_mime

    @staticmethod
    def parser_json(texte: str) -> dict:
        """Transforme la réponse texte du modèle en dictionnaire Python.

        Ne tente aucune réparation : un modèle qui ne renvoie pas un JSON
        valide doit être compté comme une erreur de lecture, pas corrigé
        silencieusement.
        """
        return json.loads(texte)

    def lire_document(self, chemin_image: str, prompt: str) -> dict:
        """Envoie un document au modèle et renvoie (extraction, latence_s, erreur).

        `extraction` est le dictionnaire JSON renvoyé par le modèle (ou None
        si la réponse n'était pas un JSON valide). `erreur` contient le
        message d'exception le cas échéant.
        """
        début = time.monotonic()
        erreur = None
        extraction = None
        # 3 essais : le niveau gratuit renvoie parfois une erreur 503/429
        # temporaire ("forte demande"), pas une vraie limite de qualité.
        for essai in range(3):
            try:
                texte_brut = self._appeler_modele(chemin_image, prompt)
                extraction = self.parser_json(texte_brut)
                erreur = None
                break
            except Exception as exc:  # volontairement large : on veut mesurer tous les échecs
                erreur = f"{type(exc).__name__}: {exc}"
                if essai < 2:
                    time.sleep(5 * (essai + 1))
        latence_s = time.monotonic() - début
        return {"extraction": extraction, "latence_s": round(latence_s, 2), "erreur": erreur}

    def _appeler_modele(self, chemin_image: str, prompt: str) -> str:
        """Appelle l'API du fournisseur et renvoie le texte brut de la réponse.

        À implémenter par chaque agent concret (AgentGemini, AgentGroq,
        AgentMistral) : connexion, choix du modèle, mode JSON, température 0.
        """
        raise NotImplementedError
