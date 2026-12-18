"""Tests du choix du client d'IA (ticket #18), sans vraie clé et sans internet.

Choix : on passe un faux environnement à creer_client() (paramètre
« environnement ») au lieu de modifier le vrai .env. Créer un client Gemini
avec une fausse clé n'appelle pas internet : la clé n'est vérifiée par
Google qu'au premier envoi.

Lancer (depuis le dossier backend/) : python -m unittest discover tests
"""

import unittest

from agents.agent import ErreurAgent
from agents.choix_client import CLE_EXEMPLE, creer_client


class TestChoixClient(unittest.TestCase):
    """Vérifie que le .env mène au bon client, ou à un message clair."""

    def test_fournisseur_inconnu(self):
        """Une faute dans IA_FOURNISSEUR donne la liste des valeurs possibles."""
        with self.assertRaises(ErreurAgent) as erreur:
            creer_client("chatgpt", environnement={})
        self.assertIn("gemini, groq, mistral", str(erreur.exception))

    def test_cle_manquante(self):
        """Sans clé, le message nomme la variable à ajouter dans le .env."""
        with self.assertRaises(ErreurAgent) as erreur:
            creer_client("gemini", environnement={})
        self.assertIn("GEMINI_API_KEY", str(erreur.exception))

    def test_cle_d_exemple_refusee(self):
        """Le texte laissé dans .env.example ne compte pas comme une clé."""
        with self.assertRaises(ErreurAgent):
            creer_client("gemini", environnement={"GEMINI_API_KEY": CLE_EXEMPLE})

    def test_gemini_modele_par_defaut(self):
        """Sans IA_MODELE, le client garde son modèle par défaut (choisi après les essais du 17/12)."""
        client = creer_client("Gemini ", environnement={"GEMINI_API_KEY": "fausse-cle"})
        self.assertEqual(client.nom, "Gemini")
        self.assertEqual(client.modele, "gemini-3.6-flash")

    def test_gemini_modele_choisi(self):
        """IA_MODELE remplace le modèle par défaut, sans toucher au code."""
        client = creer_client("gemini", modele="gemini-4-hydrogen",
                              environnement={"GEMINI_API_KEY": "fausse-cle"})
        self.assertEqual(client.modele, "gemini-4-hydrogen")


if __name__ == "__main__":
    unittest.main()
