"""Tests des modèles de secours du client Gemini (ticket #19), sans internet.

Choix : on remplace seulement l'appel réseau (self.client.models) par une
fausse réponse de Google. Créer un ClientGemini avec une fausse clé n'appelle
pas internet : la clé n'est vérifiée qu'au premier envoi.

Lancer (depuis le dossier backend/) : python -m unittest discover tests
"""

import unittest
from types import SimpleNamespace

from agents.agent import ErreurAgent
from agents.agent_lecture import AgentLecture
from agents.choix_client import creer_client
from agents.client_gemini import ClientGemini
# « tests.test_... » : marche avec unittest et avec pytest (voir test_documents.py)
from tests.test_agent_lecture import photo
from tests.test_documents import reponse


class ErreurGoogle(Exception):
    """Imite les erreurs de la bibliothèque google-genai, qui portent un code HTTP."""

    def __init__(self, code: int):
        super().__init__(f"{code} erreur de test")
        self.code = code


class FauxModeles:
    """Remplace client.models : rend, modèle par modèle, une erreur ou un texte."""

    def __init__(self, reponses: dict):
        self.reponses = reponses
        self.appels = []

    def generate_content(self, model, contents, config):
        self.appels.append(model)
        resultat = self.reponses[model]
        if isinstance(resultat, Exception):
            raise resultat
        return SimpleNamespace(text=resultat)


def client_avec(reponses: dict, **reglages) -> ClientGemini:
    """Un client Gemini dont les réponses de Google sont simulées."""
    client = ClientGemini("fausse-cle", **reglages)
    client.client = SimpleNamespace(models=FauxModeles(reponses))
    return client


class TestModelesDeSecours(unittest.TestCase):
    """Le principal saturé : on passe au secours ; autre erreur : on s'arrête."""

    def test_principal_disponible(self):
        """Le principal répond : le secours n'est jamais appelé."""
        client = client_avec({"gemini-3.6-flash": "{}"})
        self.assertEqual(client.envoyer("s", "c", 0), "{}")
        self.assertEqual(client.client.models.appels, ["gemini-3.6-flash"])

    def test_principal_sature(self):
        """503 sur le principal : le secours lit, et la trace dit lequel a répondu."""
        client = client_avec({"gemini-3.6-flash": ErreurGoogle(503), "gemini-3.8-flash": reponse()})
        resultat = AgentLecture(client).lire(photo(), "facture")
        self.assertEqual(resultat["modele"], "Gemini/gemini-3.8-flash")
        self.assertEqual(client.client.models.appels, ["gemini-3.6-flash", "gemini-3.8-flash"])

    def test_tous_satures(self):
        """Tous saturés : l'erreur remonte (documents.py relancera plus tard)."""
        client = client_avec({"gemini-3.6-flash": ErreurGoogle(503), "gemini-3.8-flash": ErreurGoogle(503)})
        with self.assertRaises(ErreurGoogle):
            client.envoyer("s", "c", 0)

    def test_limite_429_secours(self):
        """429 (limite de débit) : le secours a sa propre limite, il lit (mesure du 18/12)."""
        client = client_avec({"gemini-3.6-flash": ErreurGoogle(429), "gemini-3.8-flash": "{}"})
        self.assertEqual(client.envoyer("s", "c", 0), "{}")
        self.assertEqual(client.client.models.appels, ["gemini-3.6-flash", "gemini-3.8-flash"])

    def test_cle_refusee_pas_de_secours(self):
        """403 (clé refusée) : même erreur partout, on n'essaie pas les autres modèles."""
        client = client_avec({"gemini-3.6-flash": ErreurGoogle(403), "gemini-3.8-flash": "{}"})
        with self.assertRaises(ErreurGoogle):
            client.envoyer("s", "c", 0)
        self.assertEqual(client.client.models.appels, ["gemini-3.6-flash"])

    def test_secours_regles_ou_desactives(self):
        """Le .env choisit les secours ; une liste vide les désactive."""
        client = client_avec({"gemini-3.6-flash": ErreurGoogle(503)}, modeles_secours=[])
        with self.assertRaises(ErreurGoogle):
            client.envoyer("s", "c", 0)
        self.assertEqual(creer_client("gemini", environnement={"GEMINI_API_KEY": "x"}).modeles_secours,
                         ["gemini-3.8-flash"])


class TestResolutionImage(unittest.TestCase):
    """Le réglage IA_RESOLUTION_IMAGE (suite du #18)."""

    def test_resolution_envoyee_a_gemini(self):
        """« low » devient MEDIA_RESOLUTION_LOW ; sans réglage, on laisse Google choisir."""
        from google.genai import types
        self.assertEqual(ClientGemini("x", resolution_image="low").resolution_image,
                         types.MediaResolution.MEDIA_RESOLUTION_LOW)
        self.assertIsNone(ClientGemini("x").resolution_image)

    def test_valeur_inconnue_message_clair(self):
        """Une faute de frappe dans le .env donne un message qui dit quoi corriger."""
        with self.assertRaises(ErreurAgent) as contexte:
            ClientGemini("x", resolution_image="basse")
        self.assertIn("low, medium, high", str(contexte.exception))

    def test_cause_ecrite_dans_le_journal(self):
        """Réglage faux : la route répond « pas réglée », mais la vraie cause est dans le journal (remarque de Jane)."""
        from unittest import mock

        import routes_documents
        cause = ErreurAgent("IA_RESOLUTION_IMAGE : « basse » inconnu.")
        with mock.patch.object(routes_documents, "creer_client", side_effect=cause), \
                self.assertLogs("routes_documents", "WARNING") as journal:
            self.assertIsNone(routes_documents.client_ia_ou_none())
        self.assertIn("« basse » inconnu", journal.output[0])


if __name__ == "__main__":
    unittest.main()
