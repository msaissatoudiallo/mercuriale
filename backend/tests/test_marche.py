"""Tests du marché français INSEE (ticket #64), sans internet.

Choix : une petite réponse de l'INSEE écrite à la main (même format SDMX que
la vraie), et un faux transport httpx pour simuler l'INSEE en panne.

Lancer (depuis le dossier backend/) : python -m unittest discover tests
"""

import unittest

import httpx2 as httpx
from fastapi.testclient import TestClient

from alertes import donnees_alertes
from main import app
from marche import (DUREE_CACHE_PANNE_SECONDES, DUREE_CACHE_SECONDES, ENSEMBLE, Marche, duree_cache, mois_avant,
                    telecharger)
from prix import donnees_prix
from routes_alertes import base_ou_503, marche_du_jour
# « tests.test_... » : marche avec unittest et avec pytest (remarque de Jane sur la PR #59)
from tests.test_alertes import MAINTENANT, creer


def serie_xml(idbank: str, valeurs: dict[str, str]) -> str:
    """Une série au format de l'INSEE, du mois le plus récent au plus ancien, comme la vraie."""
    obs = "".join(f'<Obs TIME_PERIOD="{p}" OBS_VALUE="{v}" OBS_STATUS="A"/>' for p, v in sorted(valeurs.items(),
                                                                                                reverse=True))
    return f'<Series IDBANK="{idbank}" FREQ="M" TITLE_FR="test">{obs}</Series>'


# Beurre : 100 il y a un an, 110 il y a 3 mois, 112 le mois d'avant, 113,1 en novembre 2026
BEURRE = {"2025-11": "100", "2026-08": "110", "2026-10": "112", "2026-11": "113.1"}
# Lait de vache (matière première du beurre) : +8 % en 3 mois
LAIT = {"2025-11": "95", "2026-08": "100", "2026-11": "108"}
# Ensemble de l'alimentaire, avec un mois manquant (« NaN ») qui doit être ignoré
ENSEMBLE_XML = {"2025-11": "120", "2026-08": "128", "2026-11": "130", "2026-12": "NaN"}
REPONSE_INSEE = ("<message:DataSet>" + serie_xml("010763694", BEURRE) + serie_xml("010776693", LAIT)
                 + serie_xml(ENSEMBLE["id"], ENSEMBLE_XML) + "</message:DataSet>")


def alerte_beurre(**plus) -> dict:
    """L'alerte beurre de la démo : 8,20 €/kg le 5/11, 9,30 €/kg le 14/11 (+13,4 %)."""
    return {"ancien_prix": 8.20, "nouveau_prix": 9.30, "variation_pct": 13.4,
            "date_ancien_prix": "2026-11-05", "date_document": "2026-11-14", **plus}


class TestMarche(unittest.TestCase):
    """Lecture de l'INSEE, familles de produits et prix au rythme du marché."""

    def setUp(self):
        self.marche = Marche.depuis_xml(REPONSE_INSEE)

    def test_mois_avant(self):
        self.assertEqual((mois_avant("2026-02", 3), mois_avant("2026-11", 12)), ("2025-11", "2025-11"))

    def test_lecture_et_evolutions(self):
        """Les évolutions se calculent depuis le dernier mois connu, et une valeur « NaN » est ignorée."""
        beurre = self.marche.series["010763694"]
        self.assertEqual((beurre.mois, beurre.evolution(1), beurre.evolution(3), beurre.evolution(12)),
                         ("novembre 2026", 1.0, 2.8, 13.1))
        self.assertIsNone(beurre.evolution(6))  # mai 2026 absent
        self.assertEqual(self.marche.series[ENSEMBLE["id"]].periode, "2026-11")

    def test_familles(self):
        noms = ["Beurre de tourage 82 %", "Farine T65", "Pain au chocolat", "Levure fraîche", "Crème UHT 35%"]
        self.assertEqual([Marche.famille(n)["cle"] for n in noms],
                         ["beurre", "farine", "viennoiserie", "ingredients", "creme"])
        self.assertIsNone(Marche.famille("Article divers"))

    def test_fiche_du_beurre(self):
        """Le bloc du beurre, avec sa matière première (le lait de vache)."""
        fiche = self.marche.pour_produit("Beurre de tourage 82 %")
        self.assertEqual((fiche["indice"], fiche["evolution_3_mois"], fiche["tendance"], fiche["approximatif"]),
                         ("Beurre", 2.8, "hausse", False))
        self.assertEqual((fiche["amont"]["indice"], fiche["amont"]["evolution_3_mois"]), ("Lait de vache", 8.0))
        self.assertIsNone(fiche["prix_kg"])  # un indice, pas un prix au kilo

    def test_produit_sans_famille(self):
        """Sans famille reconnue : l'ensemble de l'alimentaire, signalé comme approximatif."""
        fiche = self.marche.pour_produit("Article divers")
        self.assertEqual((fiche["indice"], fiche["approximatif"]), ("Produits alimentaires (ensemble)", True))

    def test_indices_approches(self):
        """Fruits secs, levure et sel : l'indice INSEE est plus large que la famille, c'est signalé."""
        approches = [Marche.famille(n).get("approximatif", False) for n in ("Amandes effilées", "Levure", "Beurre")]
        self.assertEqual(approches, [True, True, False])

    def test_famille_sans_donnees(self):
        """Farine absente de la réponse : pas de bloc, plutôt qu'un chiffre faux."""
        self.assertIsNone(self.marche.pour_produit("Farine T65"))

    def test_au_rythme_du_marche(self):
        """9 jours entre les factures : on compare au dernier mois connu (+1 %)."""
        rythme = Marche.au_rythme(alerte_beurre(), self.marche.pour_produit("Beurre"))
        self.assertEqual(rythme, {"mois_compares": 1, "evolution_marche": 1.0, "prix_kg": 8.28, "ecart_kg": 1.02,
                                  "ecart_points": 12.4})

    def test_au_rythme_duree_sans_serie_exacte(self):
        """2 mois entre les factures : pas d'évolution sur 2 mois, on prend 3 mois."""
        rythme = Marche.au_rythme(alerte_beurre(date_ancien_prix="2026-09-14"), self.marche.pour_produit("Beurre"))
        self.assertEqual((rythme["mois_compares"], rythme["evolution_marche"]), (2, 2.8))

    def test_au_rythme_sans_donnees(self):
        self.assertIsNone(Marche.au_rythme(alerte_beurre(), None))
        self.assertIsNone(Marche.au_rythme(alerte_beurre(ancien_prix=None), self.marche.pour_produit("Beurre")))

    def test_vue_ensemble(self):
        vue = self.marche.vue_ensemble()
        self.assertEqual([l["cle"] for l in vue["lignes"]], ["beurre"])
        self.assertIsNone(Marche({}).vue_ensemble())


class TestTelechargement(unittest.TestCase):
    """L'appel à l'INSEE, avec un faux transport (jamais internet dans les tests)."""

    def test_insee_repond(self):
        transport = httpx.MockTransport(lambda demande: httpx.Response(200, text=REPONSE_INSEE))
        self.assertIn("010763694", telecharger(transport).series)

    def test_insee_en_panne(self):
        """INSEE en panne : un marché vide, jamais d'erreur ; l'application marche sans le marché."""
        for reponse in (httpx.Response(500), httpx.Response(503, text="maintenance")):
            transport = httpx.MockTransport(lambda demande, r=reponse: r)
            self.assertEqual(telecharger(transport).series, {})

    def test_duree_du_cache(self):
        """INSEE en panne : redemandée après 5 minutes, pas à chaque écran (remarque de Jane, PR #66)."""
        self.assertEqual((duree_cache(Marche({})), duree_cache(Marche.depuis_xml(REPONSE_INSEE))),
                         (DUREE_CACHE_PANNE_SECONDES, DUREE_CACHE_SECONDES))

    def test_insee_injoignable(self):
        def coupure(demande):
            raise httpx.ConnectError("pas de réseau")
        self.assertEqual(telecharger(httpx.MockTransport(coupure)).series, {})


class TestBranchement(unittest.TestCase):
    """Le marché dans les alertes et dans Mes prix."""

    def setUp(self):
        _, self.base, _ = creer()
        self.marche = Marche.depuis_xml(REPONSE_INSEE)

    def test_alertes_avec_le_marche(self):
        beurre = donnees_alertes(self.base, MAINTENANT, self.marche)["a_decider"][0]
        self.assertEqual(beurre["marche_france"]["indice"], "Beurre")
        self.assertIsNotNone(beurre["marche_au_rythme"])

    def test_alertes_sans_le_marche(self):
        """INSEE en panne : les alertes arrivent quand même, sans le bloc du marché."""
        beurre = donnees_alertes(self.base, MAINTENANT, Marche({}))["a_decider"][0]
        self.assertEqual((beurre["marche_france"], beurre["marche_au_rythme"]), (None, None))

    def test_mes_prix_avec_le_marche(self):
        d = donnees_prix(self.base, marche=self.marche)
        self.assertEqual(d["prix"][0]["marche_france"]["indice"], "Beurre")
        self.assertEqual(d["marche"]["lignes"][0]["libelle"], "Beurre")

    def test_routes(self):
        app.dependency_overrides[base_ou_503] = lambda: self.base
        app.dependency_overrides[marche_du_jour] = lambda: self.marche
        self.addCleanup(app.dependency_overrides.clear)
        web = TestClient(app)
        self.assertEqual(web.get("/alertes").json()["a_decider"][0]["marche_france"]["evolution_3_mois"], 2.8)
        self.assertEqual(web.get("/prix").json()["marche"]["lignes"][0]["cle"], "beurre")


if __name__ == "__main__":
    unittest.main()
