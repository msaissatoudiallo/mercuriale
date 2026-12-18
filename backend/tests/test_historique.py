"""Tests de l'Historique, onglets Factures et Devis (ticket #67), sans internet.

Choix : on réutilise la fausse base Supabase du #31 (test_alertes.py).

Lancer (depuis le dossier backend/) : python -m unittest discover tests
"""

import unittest

from fastapi.testclient import TestClient

from historique import donnees_historique
from main import app
from routes_alertes import base_ou_503
# « tests.test_... » : marche avec unittest et avec pytest (remarque de Jane sur la PR #59)
from tests.test_alertes import AILLEURS, ICI, fausse_base, ligne


def document(identifiant, type_document="facture", statut="validee", boulangerie=ICI, **plus):
    """Un document de la table documents."""
    return {"id": identifiant, "boulangerie_id": boulangerie, "type_document": type_document, "statut": statut,
            "fournisseur_id": 1, "numero_document": f"N-{identifiant}", "date_document": "2026-11-14",
            "traite_le": "2026-12-18T10:05:00+00:00", **plus}


def ligne_de(document_id, produit, montant, **plus):
    """Une ligne enregistrée, rattachée à son document."""
    return ligne(produit, 9.30, 60, "2026-11-14", document_id=document_id, montant_ht=montant, **plus)


class TestHistorique(unittest.TestCase):
    """Les documents validés, avec ce qui a été enregistré."""

    def setUp(self):
        self.supabase, self.base = fausse_base(
            documents=[document(1), document(2, "devis"), document(3, statut="en_attente"),
                       document(4, statut="refusee"), document(5, boulangerie=AILLEURS)],
            lignes_facture=[ligne_de(1, "Beurre de tourage 82 %", 558.0, id=1),
                            ligne_de(1, "Levure fraîche", 34.0, id=2), ligne_de(5, "Autre", 1.0, id=3)],
            lignes_devis=[ligne_de(2, "Crème 35 %", None, id=1)])

    def test_factures_et_devis_valides(self):
        """Seulement les documents validés de cette boulangerie, rangés par type."""
        d = donnees_historique(self.base)
        self.assertEqual(([f["id"] for f in d["factures"]], [f["id"] for f in d["devis"]]), ([1], [2]))

    def test_fiche_d_une_facture(self):
        """Fournisseur, numéro, dates, total et lignes : ce qui a été lu et enregistré."""
        facture = donnees_historique(self.base)["factures"][0]
        self.assertEqual((facture["fournisseur"], facture["numero_document"], facture["date_document"],
                          facture["valide_le"], facture["total_ht"]),
                         ("Grossiste Leduc", "N-1", "2026-11-14", "2026-12-18", 592.0))
        self.assertEqual([l["produit"] for l in facture["lignes"]], ["Beurre de tourage 82 %", "Levure fraîche"])

    def test_devis_sans_total(self):
        """Un tarif n'a pas de montant : pas de total inventé."""
        self.assertIsNone(donnees_historique(self.base)["devis"][0]["total_ht"])

    def test_base_vide(self):
        _, base = fausse_base()
        self.assertEqual(donnees_historique(base), {"factures": [], "devis": []})

    def test_route(self):
        app.dependency_overrides[base_ou_503] = lambda: self.base
        self.addCleanup(app.dependency_overrides.clear)
        web = TestClient(app)
        self.assertEqual(web.get("/historique").json()["factures"][0]["id"], 1)
        self.supabase.en_panne = True
        self.assertEqual(web.get("/historique").status_code, 503)


if __name__ == "__main__":
    unittest.main()
