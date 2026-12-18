"""Tests de l'écran Mes prix (ticket #58), sans clé et sans internet.

Choix : on réutilise la fausse base Supabase du #31 (test_alertes.py).

Lancer (depuis le dossier backend/) : python -m unittest discover tests
"""

import unittest
from datetime import date

from fastapi.testclient import TestClient

from main import app
from prix import donnees_prix, prix_par_produit
from marche import Marche
from routes_alertes import base_ou_503, marche_du_jour
# « tests.test_... » : marche avec unittest et avec pytest (remarque de Jane sur la PR #59)
from tests.test_alertes import AILLEURS, fausse_base, ligne

AUJOURD_HUI = date(2026, 11, 20)
LEDUC, BOCAGE = {"fournisseur": "Grossiste Leduc"}, {"fournisseur": "Crèmerie du Bocage"}


def beurre(prix, jour, fournisseur_id=1, **plus):
    """Une ligne de beurre, chez Leduc (1) ou à la Crèmerie du Bocage (2)."""
    nom = LEDUC if fournisseur_id == 1 else BOCAGE
    return ligne("Beurre de tourage 82 %", prix, 60, jour, fournisseur_id, **{**nom, **plus})


class TestPrixParProduit(unittest.TestCase):
    """Les règles, sur de simples listes."""

    def fiche(self, achats, devis=()):
        """La fiche du seul produit de la liste."""
        fiches = prix_par_produit(achats, list(devis), AUJOURD_HUI)
        self.assertEqual(len(fiches), 1)
        return fiches[0]

    def test_dernier_prix_et_variation(self):
        """Beurre de la démo des CMO : 8,20 puis 9,30 €/kg, soit +13,4 %."""
        fiche = self.fiche([beurre(8.20, "2026-11-09", id=1), beurre(9.30, "2026-11-14", id=2)])
        self.assertEqual((fiche["prix"], fiche["date"], fiche["variation_pct"]), (9.3, "2026-11-14", 13.4))

    def test_premier_achat(self):
        """Une seule facture : pas de variation inventée."""
        self.assertIsNone(self.fiche([beurre(9.30, "2026-11-14")])["variation_pct"])

    def test_variation_chez_le_meme_fournisseur(self):
        """Un achat chez un autre fournisseur entre deux factures ne fausse pas la variation."""
        fiche = self.fiche([beurre(8.00, "2026-11-01"), beurre(5.00, "2026-11-10", 2), beurre(8.80, "2026-11-14")])
        self.assertEqual(fiche["variation_pct"], 10.0)

    def test_meme_facture(self):
        """Deux lignes du même jour ne font pas une hausse."""
        self.assertIsNone(self.fiche([beurre(8.00, "2026-11-14", id=1),
                                      beurre(8.80, "2026-11-14", id=2)])["variation_pct"])

    def test_moins_cher_ailleurs(self):
        """Le devis le moins cher d'un autre fournisseur est proposé."""
        achats = [beurre(9.30, "2026-11-14")]
        devis = [beurre(8.90, "2026-11-10", 2), beurre(8.35, "2026-11-12", 2)]
        self.assertEqual(self.fiche(achats, devis)["moins_cher"], {"fournisseur": "Crèmerie du Bocage", "prix": 8.35})

    def test_devis_ecartes(self):
        """Trop vieux, expiré, en promo, plus cher, ou chez le même fournisseur : pas proposé."""
        achats = [beurre(9.30, "2026-11-14")]
        for nom, devis in {
            "plus de 30 jours, sans date de fin": beurre(8.35, "2026-10-01", 2),
            "date de fin passée": beurre(8.35, "2026-11-10", 2, date_fin_validite="2026-11-15"),
            "promo": beurre(8.35, "2026-11-10", 2, type_prix="promo"),
            "plus cher": beurre(9.50, "2026-11-10", 2),
            "même prix affiché": beurre(9.299, "2026-11-10", 2),
            "même fournisseur": beurre(8.35, "2026-11-10", 1),
        }.items():
            with self.subTest(nom):
                self.assertIsNone(self.fiche(achats, [devis])["moins_cher"])

    def test_catalogue_encore_valable(self):
        """Un catalogue de plus de 30 jours compte tant que sa date de fin n'est pas passée."""
        catalogue = beurre(8.35, "2026-10-01", 2, date_fin_validite="2026-12-31")
        self.assertEqual(self.fiche([beurre(9.30, "2026-11-14")], [catalogue])["moins_cher"]["prix"], 8.35)

    def test_fournisseur_inconnu(self):
        """Un fournisseur supprimé de la base : l'écran affiche quand même un nom."""
        fiche = self.fiche([{**beurre(9.30, "2026-11-14"), "fournisseur": None}])
        self.assertEqual(fiche["fournisseur"], "Fournisseur inconnu")

    def test_lignes_inutilisables(self):
        """Sans prix au kilo ou sans date : la ligne est ignorée, sans planter."""
        self.assertEqual(prix_par_produit([beurre(None, "2026-11-14"), beurre(9.30, None)], [], AUJOURD_HUI), [])

    def test_produits_separes_et_tries(self):
        """Beurre et farine ne se mélangent pas ; la plus forte variation vient d'abord."""
        farine = [ligne("Farine T65", 0.80, 100, jour, **LEDUC) for jour in ("2026-11-01", "2026-11-14")]
        fiches = prix_par_produit([*farine, beurre(8.20, "2026-11-09"), beurre(9.30, "2026-11-14")], [], AUJOURD_HUI)
        self.assertEqual([(f["produit"], f["variation_pct"]) for f in fiches],
                         [("Beurre de tourage 82 %", 13.4), ("Farine T65", 0)])


class TestRoutePrix(unittest.TestCase):
    """La route, avec la fausse base."""

    def test_route(self):
        """GET /prix répond avec les clés que l'écran Mes prix utilise."""
        _, base = fausse_base()
        app.dependency_overrides[base_ou_503] = lambda: base
        # Jamais internet dans les tests : le marché INSEE est vide ici (testé dans test_marche.py)
        app.dependency_overrides[marche_du_jour] = lambda: Marche({})
        self.addCleanup(app.dependency_overrides.clear)
        reponse = TestClient(app).get("/prix")
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual([p["produit"] for p in reponse.json()["prix"]], ["Beurre de tourage 82 %", "Crème 35 %"])
        self.assertEqual(set(reponse.json()["prix"][0]), {"produit", "fournisseur", "unite", "prix", "date",
                                                          "variation_pct", "moins_cher", "marche_france"})

    def test_autre_boulangerie(self):
        """Les prix d'une autre boulangerie n'apparaissent jamais."""
        chez_les_autres = {**beurre(5.00, "2026-11-19"), "boulangerie_id": AILLEURS}
        _, base = fausse_base(lignes_facture=[chez_les_autres], lignes_devis=[])
        self.assertEqual(donnees_prix(base, AUJOURD_HUI), {"prix": [], "marche": None})

    def test_base_en_panne(self):
        """Base injoignable : une erreur 503 claire."""
        supabase, base = fausse_base()
        supabase.en_panne = True
        app.dependency_overrides[base_ou_503] = lambda: base
        app.dependency_overrides[marche_du_jour] = lambda: Marche({})
        self.addCleanup(app.dependency_overrides.clear)
        self.assertEqual(TestClient(app).get("/prix").status_code, 503)


if __name__ == "__main__":
    unittest.main()
