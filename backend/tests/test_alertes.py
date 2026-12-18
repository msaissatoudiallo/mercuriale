"""Tests des alertes et des décisions (ticket #31), sans clé et sans internet.

Choix : FausseSupabase imite l'adresse web de Supabase, en mémoire. On teste
donc le vrai code du serveur jusqu'à la demande envoyée à la base, sans jamais
écrire dans la vraie. FauxClient remplace l'IA.

Lancer (depuis le dossier backend/) : python -m unittest discover tests
"""

import json
import unittest
from datetime import datetime, timezone

import httpx2 as httpx
from fastapi.testclient import TestClient

from agents.agent import ClientIA
from agents.agent_redaction import AgentRedaction, est_fiable
from alertes import creer_alertes, donnees_alertes
from base_donnees import BaseDonnees
from main import app
from marche import Marche
from routes_alertes import base_ou_503, marche_du_jour

MAINTENANT = datetime(2026, 11, 15, 8, 0, tzinfo=timezone.utc)
CREE_LE = "2026-11-14T10:00:00+00:00"
ICI, AILLEURS = "boulangerie-1", "boulangerie-2"


class FausseSupabase:
    """Répond comme Supabase aux demandes utilisées par base_donnees.py."""

    def __init__(self, **tables):
        self.tables = tables
        self.en_panne = False
        self.avant_ajout = None  # pour simuler un autre clic au même instant

    @staticmethod
    def _correspond(ligne, colonne, filtre):
        operateur, _, valeur = filtre.partition(".")
        if operateur == "in":
            return str(ligne.get(colonne)) in valeur.strip("()").split(",")
        if operateur == "is":
            return ligne.get(colonne) is (valeur == "true")
        return str(ligne.get(colonne)) == valeur

    def __call__(self, demande: httpx.Request) -> httpx.Response:
        if self.en_panne:
            raise httpx.ConnectError("panne")
        assert demande.headers["apikey"] == "cle-de-test"
        table = demande.url.path.removeprefix("/rest/v1/")
        lignes = self.tables.setdefault(table, [])
        filtres = {c: v for c, v in demande.url.params.items() if c not in ("select", "order", "limit")}
        trouvees = [l for l in lignes if all(self._correspond(l, c, v) for c, v in filtres.items())]

        if demande.method == "GET":
            return httpx.Response(200, json=trouvees)
        if demande.method == "DELETE":
            self.tables[table] = [l for l in lignes if l not in trouvees]
            return httpx.Response(200, json=trouvees)
        corps = json.loads(demande.content)
        if demande.method == "PATCH":
            for ligne in trouvees:
                ligne.update(corps)
            return httpx.Response(200, json=trouvees)
        if self.avant_ajout:
            self.avant_ajout()
        ajoutees = []
        for ligne in corps if isinstance(corps, list) else [corps]:
            if table == "decisions" and any(d["alerte_id"] == ligne["alerte_id"] for d in lignes):
                return httpx.Response(409, json={"code": "23505"})
            ligne = {"id": len(lignes) + 1, "created_at": CREE_LE, "date": "2026-11-15", **ligne}
            lignes.append(ligne)
            ajoutees.append(ligne)
        return httpx.Response(201, json=ajoutees)


class FauxClient(ClientIA):
    """IA de test : rend une réponse préparée, ou tombe en panne."""

    nom = "faux"

    def __init__(self, reponse):
        super().__init__("modele-de-test")
        self.reponse = reponse
        self.consigne = ""

    def envoyer(self, systeme, consigne, temperature, fichier=None, type_mime=None):
        self.consigne = consigne
        if isinstance(self.reponse, Exception):
            raise self.reponse
        return json.dumps({"alertes": self.reponse}, ensure_ascii=False)


def ligne(produit, prix, quantite, jour, fournisseur_id=1, unite="kg", **plus):
    """Une ligne de facture ou de devis, comme dans la base."""
    return {"boulangerie_id": ICI, "fournisseur_id": fournisseur_id, "date_document": jour, "produit": produit,
            "unite_base": unite, "prix_par_unite_base": prix, "quantite_base": quantite, **plus}


BEURRE = ligne("Beurre de tourage 82 %", 9.30, 60, "2026-11-14", id=2, libelle_exact="PLAQ BEUR TOUR 82% 2KG")
CREME = ligne("Crème 35 %", 4.95, 48, "2026-11-14", id=3, unite="L", libelle_exact="CREME UHT 35% 1L")

# La facture du beurre, reprise de la démo des CMO : 8,20 → 9,30 €/kg, 220 kg en 30 jours
FACTURE = {"id": 10, "fournisseur": "Grossiste Leduc", "fournisseur_id": 1, "numero_document": "F-2026-1240",
           "date_document": "2026-11-14", "lignes": [BEURRE, CREME]}


def fausse_base(**remplacements):
    """Une boulangerie, deux fournisseurs, un historique d'achats et deux devis."""
    tables = {
        "boulangeries": [{"id": ICI, "nom": "Fournil Test", "demo": True},
                         {"id": AILLEURS, "nom": "Autre", "demo": False}],
        "fournisseurs": [
            {"id": 1, "boulangerie_id": ICI, "nom": "Grossiste Leduc", "contact": "Paul Martin",
             "email": "paul@exemple.fr", "telephone": None},
            {"id": 2, "boulangerie_id": ICI, "nom": "Crèmerie du Bocage", "contact": None},
        ],
        "lignes_facture": [ligne("Beurre de tourage 82 %", 8.20, 160, "2026-11-09", id=1), BEURRE, CREME],
        "lignes_devis": [ligne("Beurre de tourage 82 %", 8.35, None, "2026-11-10", 2, id=1),
                         ligne("Crème 35 %", 4.48, None, "2026-11-10", 2, unite="L", id=2)],
        "alertes": [],
        "decisions": [],
        **remplacements,
    }
    supabase = FausseSupabase(**tables)
    return supabase, BaseDonnees("https://test.local/", "cle-de-test", httpx.MockTransport(supabase))


def creer(client=None, **remplacements):
    """Valide la facture du beurre et rend (fausse Supabase, base, alertes créées)."""
    supabase, base = fausse_base(**remplacements)
    alertes = creer_alertes(base, supabase.tables["boulangeries"][0], FACTURE, AgentRedaction(client))
    return supabase, base, alertes


class TestCreerAlertes(unittest.TestCase):
    """Après la validation d'une facture."""

    def test_memes_chiffres_que_la_demo_des_cmo(self):
        _, _, (beurre, creme) = creer()
        self.assertEqual(beurre["type_alerte"], "hausse_et_moins_cher_ailleurs")
        self.assertEqual((beurre["variation_pct"], beurre["impact_mensuel"], beurre["economie_mensuelle"]), (13.4, 242, 209))
        self.assertEqual((creme["type_alerte"], creme["economie_mensuelle"]), ("moins_cher_ailleurs", 23))
        self.assertEqual((beurre["boulangerie_id"], beurre["document_id"]), (ICI, 10))

    def test_textes_modeles_sans_ia(self):
        _, _, (beurre, creme) = creer()
        self.assertEqual(beurre["alerte"], "Beurre de tourage 82 % : 8,20 € → 9,30 €/kg, +13,4 %, 242 € de plus par mois, "
                                           "8,35 €/kg chez Crèmerie du Bocage (+11,4 % d'écart, 209 € par mois à gagner)")
        self.assertIn("F-2026-1240 du 14/11/2026", beurre["sources"])
        self.assertTrue(beurre["message_negociation"].startswith("Bonjour Paul Martin,"))
        self.assertTrue(beurre["message_negociation"].endswith("Fournil Test"))
        self.assertNotIn("Bocage", beurre["message_negociation"])
        self.assertNotIn("passé", creme["message_negociation"])
        self.assertFalse(beurre["redaction_ia_conservee"])

    def test_facture_validee_deux_fois(self):
        supabase, base, _ = creer()
        creer_alertes(base, supabase.tables["boulangeries"][0], FACTURE, AgentRedaction(None))
        self.assertEqual(len(supabase.tables["alertes"]), 2)

    def test_rien_a_signaler(self):
        supabase, _, alertes = creer(lignes_facture=[BEURRE, CREME], lignes_devis=[])
        self.assertEqual((alertes, supabase.tables["alertes"]), ([], []))


class TestRedaction(unittest.TestCase):
    """L'IA rédige, le code vérifie chaque chiffre."""

    def textes(self, numero=1, **champs):
        """La réponse de l'IA pour une alerte : des textes corrects, sauf ceux qu'on remplace."""
        return {"id": numero, "alerte": "Beurre : 8,20 → 9,30 €/kg, +13,4 %", "doutes": "Même qualité ?",
                "message_negociation": "Bonjour, votre prix passe de 8,20 €/kg à 9,30 €/kg. Un geste ? Cordialement, Fournil Test",
                **champs}

    def test_textes_corrects_gardes(self):
        _, _, (beurre, _) = creer(FauxClient([self.textes()]))
        self.assertEqual(beurre["doutes"], "Même qualité ?")
        self.assertIn("Un geste ?", beurre["message_negociation"])
        self.assertTrue(beurre["redaction_ia_conservee"])

    def test_chiffre_invente_remplace(self):
        for faux in ("Beurre : +15,2 %", "Beurre : 300 € par mois", "Beurre le 03/10/2026", "Beurre : 9,31 €/kg",
                     "Voir https://exemple.fr"):
            with self.subTest(faux):
                _, _, (beurre, _) = creer(FauxClient([self.textes(alerte=faux)]))
                self.assertIn("8,20 € → 9,30 €/kg", beurre["alerte"])
                self.assertEqual(beurre["doutes"], "Même qualité ?")  # les autres textes restent
                self.assertFalse(beurre["redaction_ia_conservee"])

    def test_concurrent_jamais_nomme_au_fournisseur(self):
        message = "Bonjour, la crèmerie du Bocage est à 8,35 €/kg. Cordialement, Fournil Test"
        _, _, (beurre, _) = creer(FauxClient([self.textes(message_negociation=message)]))
        self.assertNotIn("bocage", beurre["message_negociation"].lower())

    def test_pas_de_hausse_inventee(self):
        message = "Bonjour, votre prix est passé à 4,95 €/L. Cordialement, Fournil Test"
        _, _, (_, creme) = creer(FauxClient([self.textes(2, message_negociation=message)]))
        self.assertIn("Nous faisons le point", creme["message_negociation"])

    def test_panne_de_l_ia(self):
        for reponse in (RuntimeError("quota dépassé"), "pas une liste"):
            with self.subTest(str(reponse)):
                _, _, alertes = creer(FauxClient(reponse))
                self.assertEqual(len(alertes), 2)
                self.assertIn("242 €", alertes[0]["alerte"])

    def test_coordonnees_jamais_envoyees_a_l_ia(self):
        client = FauxClient([self.textes()])
        creer(client)
        self.assertIn("13,4 %", client.consigne)
        self.assertNotIn("Paul Martin", client.consigne)
        self.assertNotIn("paul@exemple.fr", client.consigne)

    def test_milliers_et_petits_nombres(self):
        alerte = {"produit": "Beurre 82 %", "textes": {"impact": "1240 €"}}
        self.assertTrue(est_fiable("1 240 € par mois, depuis 2 semaines, beurre à 82 %", alerte))
        self.assertFalse(est_fiable("1 250 € par mois", alerte))


class TestRoutes(unittest.TestCase):
    """Les deux adresses appelées par les écrans."""

    def setUp(self):
        self.supabase, self.base, _ = creer()
        app.dependency_overrides[base_ou_503] = lambda: self.base
        # Jamais internet dans les tests : le marché INSEE est vide ici (testé dans test_marche.py)
        app.dependency_overrides[marche_du_jour] = lambda: Marche({})
        self.addCleanup(app.dependency_overrides.clear)
        self.web = TestClient(app)

    def decider(self, alerte_id=1, choix="Négocier", **plus):
        return self.web.post("/decisions", json={"alerte_id": alerte_id, "choix": choix, **plus})

    def test_alertes_dans_la_forme_des_ecrans(self):
        d = donnees_alertes(self.base, MAINTENANT)
        self.assertEqual([a["produit"] for a in d["a_decider"]], ["Beurre de tourage 82 %", "Crème 35 %"])
        # 242 + 23 : le beurre compte une seule fois, pas 242 + 209
        self.assertEqual(d["semaine"], {"hausse_mensuelle": 242, "a_gagner": 265, "produits": ["Beurre de tourage 82 %"]})
        beurre = d["a_decider"][0]
        self.assertEqual((beurre["type_alerte"], beurre["unite"], beurre["a_gagner"]), ("hausse_et_ailleurs", "kg", 242))
        self.assertEqual(beurre["coordonnees"]["email"], "paul@exemple.fr")

    def test_decision_enregistree(self):
        reponse = self.decider()
        self.assertEqual((reponse.status_code, reponse.json()["choix"]), (200, "Négocier"))
        d = self.web.get("/alertes").json()
        self.assertEqual([a["id"] for a in d["a_decider"]], [2])
        self.assertEqual((d["decisions"][0]["alerte_id"], d["decisions"][0]["alerte"]["produit"]), (1, "Beurre de tourage 82 %"))

    def test_hausse_decidee_reste_dans_la_semaine(self):
        self.decider()
        semaine = donnees_alertes(self.base, MAINTENANT)["semaine"]
        self.assertEqual((semaine["hausse_mensuelle"], semaine["a_gagner"]), (242, 23))

    def test_une_seule_decision_par_alerte(self):
        self.decider()
        self.assertEqual(self.decider().status_code, 200)  # double clic
        self.assertEqual(self.decider(choix="Garder").status_code, 409)
        self.assertEqual([d["choix"] for d in self.supabase.tables["decisions"]], ["Négocier"])

    def test_changer_d_avis(self):
        self.decider()
        self.assertEqual(self.decider(choix="Garder", changer=True).json()["choix"], "Garder")
        self.assertEqual(len(self.supabase.tables["decisions"]), 1)
        self.assertIn("modifie_le", self.supabase.tables["decisions"][0])

    def test_deux_clics_au_meme_instant(self):
        def autre_clic():
            self.supabase.avant_ajout = None
            self.supabase.tables["decisions"].append({"id": 9, "alerte_id": 1, "choix": "Négocier", "date": "2026-11-15"})
        self.supabase.avant_ajout = autre_clic
        self.assertEqual(self.decider().json()["decision_id"], 9)

    def test_annuler(self):
        """« Annuler » juste après : l'alerte revient dans « À décider », deux fois de suite sans erreur."""
        self.decider()
        for _ in range(2):
            self.assertEqual(self.web.post("/decisions/1/annulation").status_code, 200)
        self.assertEqual(self.supabase.tables["decisions"], [])
        self.assertEqual([a["id"] for a in self.web.get("/alertes").json()["a_decider"]], [1, 2])

    def test_message_envoye(self):
        """Le message parti, l'écran le sait au retour ; un autre choix efface cette date."""
        self.decider()
        self.assertEqual(self.web.post("/decisions/1/message-envoye").status_code, 200)
        self.assertTrue(self.web.get("/alertes").json()["decisions"][0]["message_envoye_le"])
        self.decider(choix="Garder", changer=True)
        self.assertIsNone(self.supabase.tables["decisions"][0]["message_envoye_le"])

    def test_message_envoye_sans_negociation(self):
        """Pas de décision « Négocier » : refusé clairement, rien n'est noté."""
        self.assertEqual(self.web.post("/decisions/1/message-envoye").status_code, 409)
        self.decider(choix="Garder")
        self.assertEqual(self.web.post("/decisions/1/message-envoye").status_code, 409)
        self.assertEqual(self.web.post("/decisions/12345/message-envoye").status_code, 404)

    def test_alerte_d_une_autre_boulangerie(self):
        self.supabase.tables["alertes"].append({**self.supabase.tables["alertes"][0], "id": 99, "boulangerie_id": AILLEURS})
        self.assertEqual(self.decider(99).status_code, 404)
        self.assertEqual(self.web.post("/decisions/99/annulation").status_code, 404)
        self.assertNotIn(99, [a["id"] for a in self.web.get("/alertes").json()["a_decider"]])

    def test_demandes_refusees(self):
        self.assertEqual(self.decider(choix="Commander").status_code, 422)
        self.assertEqual(self.decider("1 or 1=1").status_code, 422)
        self.assertEqual(self.decider(12345).status_code, 404)
        self.assertEqual(self.supabase.tables["decisions"], [])

    def test_base_en_panne(self):
        self.supabase.en_panne = True
        for reponse in (self.web.get("/alertes"), self.decider()):
            self.assertEqual(reponse.status_code, 503)
            self.assertIn("ne répond pas", reponse.json()["detail"])
            self.assertNotIn("cle-de-test", reponse.text)

    def test_base_vide(self):
        _, base = fausse_base()
        d = donnees_alertes(base, MAINTENANT)
        self.assertEqual((d["a_decider"], d["decisions"], d["semaine"]["a_gagner"]), ([], [], 0))


if __name__ == "__main__":
    unittest.main()
