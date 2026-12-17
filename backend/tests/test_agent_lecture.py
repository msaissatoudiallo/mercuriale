"""Tests de l'agent de lecture (ticket #18), sans clé et sans internet.

Choix : un faux client IA (FauxClient) renvoie des réponses préparées à
l'avance. On teste ainsi tout ce que fait NOTRE code (prompt, contrôle du
JSON, deuxième essai, refus des mauvais fichiers, mauvais type de document,
compatibilité avec calculs.py) sans dépendre d'un fournisseur d'IA.
La lecture réelle sera testée à part, avec une clé, sur les documents de test.

Lancer (depuis le dossier backend/) : python -m unittest discover tests
"""

import json
import unittest
from datetime import date
from pathlib import Path

from agents.agent import Agent, ClientIA, ErreurAgent
from agents.agent_lecture import TAILLE_MAX, AgentLecture
from calculs import normaliser_document

# Documents fictifs des CMO (reference/documents-test/, PR #41)
DOCUMENTS = Path(__file__).resolve().parents[2] / "reference" / "documents-test"

# Ce qu'une IA devrait répondre pour photo-facture-01 (facture Leduc F-2026-1240),
# recopié à la main depuis la photo
REPONSE_LEDUC = {
    "type_document_lu": "facture",
    "fournisseur": "GROSSISTE LEDUC",
    "numero_document": "F-2026-1240",
    "date": "2026-11-14",
    "qualite_image": "nette",
    "remise_pied_pct": None,
    "frais_hors_produits": [],
    "lignes": [
        {"libelle_exact": "PLAQ BEUR TOUR 82% 2KG", "produit": "Beurre de tourage 82 %", "quantite": 30,
         "prix_unitaire_ht": 18.60, "montant_ht": 558.00, "poids_ou_volume_unitaire": 2,
         "unite_contenance": "kg", "nb_unites_par_colis": 1, "unite_base": "kg", "confiance": 0.98},
        {"libelle_exact": "LEVURE FRAICHE 500G", "produit": "Levure fraîche", "quantite": 20,
         "prix_unitaire_ht": 1.40, "montant_ht": 28.00, "poids_ou_volume_unitaire": 500,
         "unite_contenance": "g", "nb_unites_par_colis": 1, "unite_base": "kg", "confiance": 0.97},
    ],
}


class FauxClient(ClientIA):
    """Client IA de test : rend, dans l'ordre, les réponses qu'on lui donne,
    et garde chaque demande reçue pour qu'on puisse la vérifier."""

    nom = "faux"

    def __init__(self, *reponses: str):
        super().__init__(modele="modele-de-test")
        self.reponses = list(reponses)
        self.demandes = []

    def envoyer(self, systeme, consigne, temperature, fichier=None, type_mime=None):
        self.demandes.append({"systeme": systeme, "consigne": consigne, "temperature": temperature,
                              "fichier": fichier, "type_mime": type_mime})
        return self.reponses.pop(0)


def photo() -> bytes:
    """Une vraie photo de facture des CMO (JPEG)."""
    return (DOCUMENTS / "photo-facture-01.jpeg").read_bytes()


class TestAgent(unittest.TestCase):
    """Les outils communs de la classe mère."""

    def test_json_entoure_de_balises(self):
        texte = 'Voici :\n```json\n{"a": 1}\n```'
        self.assertEqual(Agent.extraire_json(texte), {"a": 1})

    def test_json_illisible(self):
        with self.assertRaises(ErreurAgent):
            Agent.extraire_json("Je ne peux pas lire ce document.")
        with self.assertRaises(ErreurAgent):
            Agent.extraire_json('{"a": 1,,}')

    def test_type_mime_selon_le_contenu(self):
        self.assertEqual(Agent.type_mime(photo()), "image/jpeg")
        pdf = (DOCUMENTS / "M1_tarif_Cash-Pro-Nord.pdf").read_bytes()
        self.assertEqual(Agent.type_mime(pdf), "application/pdf")
        self.assertIsNone(Agent.type_mime(b"bonjour"))

    def test_client_abstrait(self):
        with self.assertRaises(NotImplementedError):
            ClientIA("x").envoyer("s", "c", 0)


class TestAgentLecture(unittest.TestCase):
    """L'agent de lecture, avec un faux client IA."""

    def test_lecture_et_compatibilite_avec_calculs(self):
        client = FauxClient(json.dumps(REPONSE_LEDUC))
        resultat = AgentLecture(client).lire(photo(), "facture", produits_connus=["Beurre de tourage 82 %"])
        self.assertTrue(resultat["bon_type"])
        self.assertEqual(resultat["type_mime"], "image/jpeg")
        self.assertEqual(resultat["modele"], "faux/modele-de-test")
        # La réponse passe telle quelle dans calculs.py (#20) : 558 € / (30 × 2 kg) = 9,30 €/kg
        doc = normaliser_document(resultat["extraction"], "facture", aujourd_hui=date(2026, 11, 20))
        self.assertEqual(doc["lignes"][0]["prix_par_unite_base"], 9.3)
        # Levure : 28 € / (20 × 0,5 kg) = 2,80 €/kg
        self.assertEqual(doc["lignes"][1]["prix_par_unite_base"], 2.8)
        self.assertEqual(doc["fournisseur"], "Grossiste Leduc")

    def test_demande_envoyee(self):
        client = FauxClient(json.dumps(REPONSE_LEDUC))
        AgentLecture(client).lire(photo(), "devis", fournisseur_saisi="Leduc", produits_connus=["Crème 35 %"])
        demande = client.demandes[0]
        self.assertEqual(demande["temperature"], 0)
        self.assertEqual(demande["type_mime"], "image/jpeg")
        self.assertIn("ne calcules jamais", demande["systeme"])
        self.assertIn("Type annoncé par le boulanger : devis", demande["consigne"])
        self.assertIn("Fournisseur indiqué : Leduc", demande["consigne"])
        self.assertIn("Crème 35 %", demande["consigne"])
        self.assertNotIn("$", demande["consigne"])  # toutes les variables sont remplacées

    def test_valeurs_par_defaut_du_prompt(self):
        consigne = AgentLecture(FauxClient()).preparer_consigne("facture")
        self.assertIn("Fournisseur indiqué : non précisé", consigne)
        self.assertIn("aucun pour l'instant", consigne)

    def test_deuxieme_essai_si_reponse_illisible(self):
        client = FauxClient("Désolé, je n'y arrive pas.", json.dumps(REPONSE_LEDUC))
        resultat = AgentLecture(client).lire(photo(), "facture")
        self.assertEqual(len(client.demandes), 2)
        self.assertEqual(len(resultat["extraction"]["lignes"]), 2)

    def test_abandon_apres_deux_essais(self):
        client = FauxClient("pas de json", "toujours pas")
        with self.assertRaises(ErreurAgent):
            AgentLecture(client).lire(photo(), "facture")
        self.assertEqual(len(client.demandes), 2)

    def test_aucune_ligne(self):
        vide = dict(REPONSE_LEDUC, lignes=[])
        client = FauxClient(json.dumps(vide), json.dumps(vide))
        with self.assertRaisesRegex(ErreurAgent, "Aucune ligne"):
            AgentLecture(client).lire(photo(), "facture")

    def test_mauvais_type(self):
        # Un devis envoyé dans l'entrée Facture : la lecture marche, mais bon_type est faux
        devis = dict(REPONSE_LEDUC, type_document_lu="devis")
        resultat = AgentLecture(FauxClient(json.dumps(devis))).lire(photo(), "facture")
        self.assertFalse(resultat["bon_type"])
        self.assertEqual(resultat["type_lu"], "devis")

    def test_document_sans_rapport(self):
        autre = {"type_document_lu": "autre", "lignes": []}
        resultat = AgentLecture(FauxClient(json.dumps(autre))).lire(photo(), "devis")
        self.assertFalse(resultat["bon_type"])

    def test_type_non_donne_par_l_ia(self):
        sans_type = {k: v for k, v in REPONSE_LEDUC.items() if k != "type_document_lu"}
        resultat = AgentLecture(FauxClient(json.dumps(sans_type))).lire(photo(), "facture")
        self.assertTrue(resultat["bon_type"])
        self.assertIsNone(resultat["type_lu"])

    def test_fichiers_refuses_sans_appeler_l_ia(self):
        client = FauxClient()
        agent = AgentLecture(client)
        for contenu, type_annonce, message in [
            (b"", "facture", "vide"),
            (b"bonjour", "facture", "Format non reconnu"),
            (b"%PDF" + b"0" * TAILLE_MAX, "facture", "10 Mo"),
            (photo(), "ticket", "Type inconnu"),
        ]:
            with self.assertRaisesRegex(ErreurAgent, message):
                agent.lire(contenu, type_annonce)
        self.assertEqual(client.demandes, [])  # aucune demande envoyée à l'IA


if __name__ == "__main__":
    unittest.main()
