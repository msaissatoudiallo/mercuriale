"""Tests de l'import des documents (ticket #19), sans clé et sans internet.

Choix : on réutilise la fausse base Supabase du #31 (test_alertes.py) et le
faux client IA du #18 (test_agent_lecture.py), plutôt que d'en écrire de
nouveaux. On teste ainsi les vraies routes du serveur, de l'envoi de la photo
jusqu'aux alertes, sans écrire dans la vraie base ni appeler Gemini.

Lancer (depuis le dossier backend/) : python -m unittest discover tests
"""

import json
import unittest
from datetime import datetime, timezone
from unittest import mock

import httpx2 as httpx  # même module que base_donnees.py et test_alertes.py

from fastapi.testclient import TestClient

import alertes
import documents
from agents.agent_lecture import AgentLecture
from main import app
from routes_alertes import base_ou_503
from routes_documents import client_ia_ou_none
# Choix : « tests.test_... » et non « test_... », pour que ces imports marchent
# avec unittest (README) ET avec pytest (remarque de Jane sur la PR #57). Le
# dossier tests/ est un paquet (__init__.py) : pytest ne trouve pas « test_... ».
from tests.test_agent_lecture import REPONSE_LEDUC, FauxClient, photo
from agents.agent_redaction import AgentRedaction
from tests.test_alertes import FACTURE, creer, fausse_base
from tests.test_alertes import FauxClient as FauxRedacteur

# L'historique : le beurre payé 8,20 €/kg chez Leduc le 09/11 (comme dans la démo
# des CMO). La facture F-2026-1240 le passe à 9,30 €/kg : une hausse à signaler.
HISTORIQUE = [{"id": 1, "boulangerie_id": "boulangerie-1", "fournisseur_id": 1, "date_document": "2026-11-09",
               "produit": "Beurre de tourage 82 %", "unite_base": "kg", "prix_par_unite_base": 8.20,
               "quantite_base": 160}]


def reponse(**changements) -> str:
    """La réponse JSON de l'IA pour la facture Leduc, avec des changements."""
    return json.dumps({**REPONSE_LEDUC, **changements}, ensure_ascii=False)


class Saturee(Exception):
    """Imite l'erreur d'une IA saturée (503), comme celle de Gemini le 17/12."""

    code = 503


class ClientSature(FauxClient):
    """Faux client qui est saturé un certain nombre de fois, puis répond."""

    def __init__(self, nb_refus: int, *reponses: str):
        super().__init__(*reponses)
        self.nb_refus = nb_refus

    def envoyer(self, *args, **kwargs):
        if self.nb_refus:
            self.nb_refus -= 1
            raise Saturee("503 UNAVAILABLE")
        return super().envoyer(*args, **kwargs)


class TestImportDocuments(unittest.TestCase):
    """Le parcours complet par les routes : envoi, suivi, type, validation."""

    def preparer(self, *reponses_ia: str, client="faux", **tables):
        """Branche le serveur sur une fausse base et un faux client IA."""
        self.supabase, base = fausse_base(lignes_facture=list(HISTORIQUE), **tables)
        self.client_ia = FauxClient(*reponses_ia) if client == "faux" else client
        app.dependency_overrides[base_ou_503] = lambda: base
        app.dependency_overrides[client_ia_ou_none] = lambda: self.client_ia
        self.addCleanup(app.dependency_overrides.clear)
        return TestClient(app)

    def envoyer(self, web, type_annonce="facture", contenu=None):
        """Envoie la photo de la facture Leduc par la route d'un des deux tunnels."""
        return web.post(f"/documents/{type_annonce}", content=photo() if contenu is None else contenu,
                        params={"nom_fichier": "photo-facture-01.jpeg"})

    def test_envoi_puis_lecture_en_arriere_plan(self):
        """Le serveur répond tout de suite (202), puis le document est lu."""
        web = self.preparer(reponse())
        envoi = self.envoyer(web)
        self.assertEqual(envoi.status_code, 202)
        self.assertEqual(envoi.json()["etat"], "lecture")
        # TestClient lance la tâche d'arrière-plan juste après la réponse
        fiche = web.get(f"/documents/{envoi.json()['id']}").json()
        self.assertEqual(fiche["etat"], "a_valider")
        self.assertEqual(fiche["fournisseur"], "Grossiste Leduc")
        self.assertEqual([l["prix_par_unite_base"] for l in fiche["lignes"]], [9.3, 2.8])
        self.assertEqual(self.client_ia.demandes[0]["type_mime"], "image/jpeg")
        self.assertEqual(len(web.get("/documents").json()["documents"]), 1)

    def test_fichier_refuse_tout_de_suite(self):
        """Un fichier qui n'est ni une photo ni un PDF est refusé avant toute lecture."""
        web = self.preparer()
        self.assertEqual(self.envoyer(web, contenu=b"pas une photo").status_code, 400)
        self.assertEqual(self.supabase.tables.get("documents", []), [])

    def test_sans_cle_ia(self):
        """Sans clé d'IA, l'envoi est refusé clairement (503), rien n'est créé."""
        web = self.preparer(client=None)
        self.assertEqual(self.envoyer(web).status_code, 503)
        self.assertEqual(self.supabase.tables.get("documents", []), [])

    def test_mauvais_bouton_puis_type_confirme(self):
        """Une facture envoyée comme devis : on demande, puis on change sans relire."""
        web = self.preparer(reponse())
        identifiant = self.envoyer(web, "devis").json()["id"]
        fiche = web.get(f"/documents/{identifiant}").json()
        self.assertEqual((fiche["etat"], fiche["type_lu"]), ("type_a_confirmer", "facture"))

        fiche = web.post(f"/documents/{identifiant}/type", json={"type_document": "facture"}).json()
        self.assertEqual((fiche["etat"], fiche["type_document"]), ("a_valider", "facture"))
        self.assertEqual(len(self.client_ia.demandes), 1)  # aucune relecture par l'IA

    def test_ni_facture_ni_devis(self):
        """Photo d'autre chose : erreur claire, pas de question « Facture ou devis ? » (bug du 18/12)."""
        web = self.preparer(json.dumps({**json.loads(reponse()), "type_document_lu": "autre", "lignes": []}))
        identifiant = self.envoyer(web).json()["id"]
        fiche = web.get(f"/documents/{identifiant}").json()
        self.assertEqual((fiche["etat"], fiche["message"]), ("erreur", documents.MESSAGE_PAS_UN_DOCUMENT))
        # Le boulanger peut le retirer de sa liste (refus), mais pas le valider
        self.assertEqual(web.post(f"/documents/{identifiant}/validation", json={"reponse": "refuser"}).status_code, 200)

    def test_document_sans_ligne_non_validable(self):
        """Aucune ligne lue : pas de faux fournisseur ni de document vide dans l'Historique (bug du 18/12)."""
        web = self.preparer(reponse())
        identifiant = self.envoyer(web).json()["id"]
        fournisseurs_avant = list(self.supabase.tables.get("fournisseurs", []))
        # Choix : on simule « aucune ligne » directement, quelle que soit la façon d'y arriver
        with mock.patch.object(documents, "lignes_validees",
                               side_effect=lambda lu, t, c, dd: (documents.normaliser_document(lu["extraction"], t), [])):
            reponse_web = web.post(f"/documents/{identifiant}/validation", json={"reponse": "valider"})
        self.assertEqual(reponse_web.status_code, 422)
        self.assertIn("Aucun prix", reponse_web.json()["detail"])
        self.assertEqual(web.get(f"/documents/{identifiant}").json()["statut"], "en_attente")
        self.assertEqual(self.supabase.tables.get("fournisseurs", []), fournisseurs_avant)

    def test_doublon(self):
        """La même facture envoyée deux fois : la seconde est refusée."""
        web = self.preparer(reponse(), reponse())
        self.envoyer(web)
        identifiant = self.envoyer(web).json()["id"]
        fiche = web.get(f"/documents/{identifiant}").json()
        self.assertEqual((fiche["etat"], fiche["statut"]), ("doublon", "refusee"))
        self.assertIn("F-2026-1240", fiche["message"])
        # La première attend encore : le message dit où elle est (retour du test d'Audrey, #67)
        self.assertIn("il attend dans « À valider »", fiche["message"])

    def test_doublon_d_une_facture_validee(self):
        """Déjà validée : le message dit quand, et où la retrouver dans l'Historique (#67)."""
        # La lecture, la rédaction des alertes en arrière-plan (2 essais, réponse refusée), la 2e lecture
        web = self.preparer(*[reponse()] * 4)
        premiere = self.envoyer(web).json()["id"]
        web.post(f"/documents/{premiere}/validation", json={"reponse": "valider"})
        fiche = web.get(f"/documents/{self.envoyer(web).json()['id']}").json()
        self.assertIn("a déjà été validé le ", fiche["message"])
        self.assertIn("Historique, onglet Factures", fiche["message"])

    def test_validation_enregistre_les_prix_et_cree_les_alertes(self):
        """Valider : les prix entrent dans la base, la hausse du beurre crée une alerte."""
        web = self.preparer(reponse())
        identifiant = self.envoyer(web).json()["id"]
        # Le boulanger ignore la ligne de levure (exemple de correction)
        resultat = web.post(f"/documents/{identifiant}/validation",
                            json={"reponse": "valider", "corrections": [{"i": 1, "ignorer": True}]}).json()
        self.assertEqual(resultat, {"statut": "validee", "nb_lignes": 1, "nb_alertes": 1})

        nouvelles = [l for l in self.supabase.tables["lignes_facture"] if l.get("document_id") == identifiant]
        self.assertEqual([(l["produit"], l["prix_par_unite_base"], l["fournisseur_id"]) for l in nouvelles],
                         [("Beurre de tourage 82 %", 9.3, 1)])
        # Hausse 8,20 → 9,30 €/kg, ET un devis de la Crèmerie du Bocage à 8,35 €/kg
        # dans la fausse base : les deux à la fois, comme dans la démo des CMO
        alerte = self.supabase.tables["alertes"][0]
        self.assertEqual((alerte["type_alerte"], alerte["ancien_prix"], alerte["nouveau_prix"]),
                         ("hausse_et_moins_cher_ailleurs", 8.2, 9.3))
        # Valider deux fois : refusé, rien n'est compté deux fois
        self.assertEqual(web.post(f"/documents/{identifiant}/validation", json={"reponse": "valider"}).status_code, 409)

    def test_attendre_la_facture_plus_ancienne(self):
        """Deux factures Leduc à valider : la plus récente attend la plus ancienne (règle des CMO)."""
        web = self.preparer(reponse(numero_document="F-2026-1240", date="2026-11-14"),
                            reponse(numero_document="F-2026-1215", date="2026-11-09"))
        recente, ancienne = self.envoyer(web).json()["id"], self.envoyer(web).json()["id"]
        fiches = {f["id"]: f for f in web.get("/documents").json()["documents"]}
        self.assertEqual(fiches[recente]["attendre"],
                         {"id": ancienne, "numero_document": "F-2026-1215", "date_document": "2026-11-09"})
        self.assertIsNone(fiches[ancienne]["attendre"])
        # Le serveur refuse aussi (autre onglet...) : 423, rien n'est enregistré
        refus = web.post(f"/documents/{recente}/validation", json={"reponse": "valider"})
        self.assertEqual(refus.status_code, 423)
        self.assertIn("F-2026-1215 du 09/11/2026", refus.json()["detail"])
        # Refuser reste possible ; et une fois l'ancienne validée, la récente passe
        self.assertEqual(web.post(f"/documents/{ancienne}/validation", json={"reponse": "valider"}).status_code, 200)
        self.assertEqual(web.post(f"/documents/{recente}/validation", json={"reponse": "valider"}).status_code, 200)

    def test_attendre_seulement_meme_fournisseur_et_type(self):
        """Un autre fournisseur ou un devis ne bloque pas une facture."""
        web = self.preparer(reponse(date="2026-11-14"),
                            reponse(fournisseur="Moulin de la Vallée", numero_document="MV-1", date="2026-11-01"),
                            reponse(type_document_lu="devis", numero_document="T-1", date="2026-11-02"))
        facture = self.envoyer(web).json()["id"]
        self.envoyer(web)
        self.envoyer(web, "devis")
        fiche = next(f for f in web.get("/documents").json()["documents"] if f["id"] == facture)
        self.assertIsNone(fiche["attendre"])

    def test_date_corrigee_avant_validation(self):
        """Remarque de Jane (PR #68) : une date mal lue bloque à tort ; corrigée, elle est prise en compte."""
        # La 1215 est du 09/11, mais l'IA a lu 05/11... et la 1240 (14/11) a été lue 02/11
        web = self.preparer(reponse(numero_document="F-2026-1215", date="2026-11-09"),
                            reponse(numero_document="F-2026-1240", date="2026-11-02"))
        f1215, f1240 = self.envoyer(web).json()["id"], self.envoyer(web).json()["id"]
        self.assertEqual(web.get(f"/documents/{f1215}").json().get("date_document"), "2026-11-09")
        bloquee = next(f for f in web.get("/documents").json()["documents"] if f["id"] == f1215)
        self.assertEqual(bloquee["attendre"]["id"], f1240)  # à tort
        # Le boulanger corrige la date de la 1240 : enregistrée tout de suite
        fiche = web.post(f"/documents/{f1240}/date", json={"date_document": "2026-11-14"}).json()
        self.assertEqual(fiche["date_document"], "2026-11-14")
        fiches = {f["id"]: f for f in web.get("/documents").json()["documents"]}
        self.assertIsNone(fiches[f1215]["attendre"])
        self.assertEqual(fiches[f1240]["attendre"]["id"], f1215)
        # Validées dans le bon ordre, la 1240 garde la date corrigée
        web.post(f"/documents/{f1215}/validation", json={"reponse": "valider"})
        web.post(f"/documents/{f1240}/validation", json={"reponse": "valider"})
        dates = {l["date_document"] for l in self.supabase.tables["lignes_facture"] if l.get("document_id") == f1240}
        self.assertEqual(dates, {"2026-11-14"})

    def test_date_corrigee_refusee(self):
        """Date invalide : 422 ; document déjà validé : 409."""
        web = self.preparer(reponse())
        identifiant = self.envoyer(web).json()["id"]
        self.assertEqual(web.post(f"/documents/{identifiant}/date", json={"date_document": "14/11"}).status_code, 422)
        web.post(f"/documents/{identifiant}/validation", json={"reponse": "valider"})
        self.assertEqual(web.post(f"/documents/{identifiant}/date", json={"date_document": "2026-11-14"}).status_code,
                         409)

    def test_date_mal_lue_ne_bloque_pas(self):
        """Photo floue lue « 16/11/2024 » : elle ne bloque pas la facture du 14/11/2026 (test du 18/12)."""
        web = self.preparer(reponse(date="2026-11-14"), reponse(numero_document="F-2024-1252", date="2024-11-16"))
        facture = self.envoyer(web).json()["id"]
        self.envoyer(web)
        fiche = next(f for f in web.get("/documents").json()["documents"] if f["id"] == facture)
        self.assertIsNone(fiche["attendre"])

    def test_refus(self):
        """Refuser : aucun prix n'est enregistré."""
        web = self.preparer(reponse())
        identifiant = self.envoyer(web).json()["id"]
        resultat = web.post(f"/documents/{identifiant}/validation", json={"reponse": "refuser"}).json()
        self.assertEqual(resultat["statut"], "refusee")
        self.assertEqual(len(self.supabase.tables["lignes_facture"]), len(HISTORIQUE))

    def test_devis_sans_alerte(self):
        """Un devis va dans les prix proposés, sans alerte (ce n'est pas un prix payé)."""
        web = self.preparer(reponse(type_document_lu="devis"))
        identifiant = self.envoyer(web, "devis").json()["id"]
        resultat = web.post(f"/documents/{identifiant}/validation", json={"reponse": "valider"}).json()
        self.assertEqual(resultat["nb_alertes"], 0)
        devis = [l for l in self.supabase.tables["lignes_devis"] if l.get("document_id") == identifiant]
        self.assertEqual([l["produit"] for l in devis], ["Beurre de tourage 82 %", "Levure fraîche"])

    def test_correction_de_contenance(self):
        """Contenance absente : le boulanger la donne, le serveur recalcule le prix au kilo."""
        lignes = [dict(REPONSE_LEDUC["lignes"][0], poids_ou_volume_unitaire=None, unite_contenance=None)]
        web = self.preparer(reponse(lignes=lignes))
        identifiant = self.envoyer(web).json()["id"]
        self.assertIsNone(web.get(f"/documents/{identifiant}").json()["lignes"][0]["prix_par_unite_base"])
        web.post(f"/documents/{identifiant}/validation",
                 json={"reponse": "valider", "corrections": [{"i": 0, "contenance": 2, "unite": "kg"}]})
        ligne = [l for l in self.supabase.tables["lignes_facture"] if l.get("document_id") == identifiant][0]
        self.assertEqual(ligne["prix_par_unite_base"], 9.3)
        self.assertIn("corrigée par le boulanger", ligne["motif_doute"])


class Limitee(Exception):
    """Imite une limite de débit de Gemini (429 RESOURCE_EXHAUSTED)."""

    code = 429


class ClientLimite(FauxClient):
    """Faux client bloqué par une limite de débit un certain nombre de fois, puis qui répond."""

    def __init__(self, nb_refus: int, message: str, *reponses: str):
        super().__init__(*reponses)
        self.nb_refus, self.message = nb_refus, message

    def envoyer(self, *args, **kwargs):
        if self.nb_refus:
            self.nb_refus -= 1
            raise Limitee(self.message)
        return super().envoyer(*args, **kwargs)


class TestLectureSaturee(unittest.TestCase):
    """L'IA saturée (503) : on relance, puis on prévient le boulanger."""

    def lire(self, client):
        """Crée un document et le fait lire, sans attendre entre les essais."""
        supabase, base = fausse_base(lignes_facture=list(HISTORIQUE))
        document = documents.enregistrer_envoi(base, "facture", "photo.jpeg", None)
        documents.lire_document(base, document["id"], photo(), AgentLecture(client), attentes=(0, 0))
        return documents.fiche_document(base.lire("documents", id=f"eq.{document['id']}")[0])

    def test_relance_apres_saturation(self):
        """Deux refus 503, puis la lecture passe au troisième essai."""
        self.assertEqual(self.lire(ClientSature(2, reponse()))["etat"], "a_valider")

    def test_relance_apres_limite_par_minute(self):
        """429 par minute (envoi groupé rapide) : on relance comme pour une saturation."""
        self.assertEqual(self.lire(ClientLimite(2, "429 RESOURCE_EXHAUSTED PerMinute", reponse()))["etat"], "a_valider")

    def test_limite_par_jour_pas_de_relance(self):
        """429 par jour : relancer ne servirait à rien avant minuit (Pacifique), on prévient tout de suite."""
        client = ClientLimite(1, "429 RESOURCE_EXHAUSTED GenerateRequestsPerDayPerProjectPerModel", reponse())
        self.assertEqual(self.lire(client)["etat"], "erreur")
        self.assertEqual(client.nb_refus, 0)  # un seul appel, pas de relance

    def test_abandon_avec_message(self):
        """Toujours saturée : la lecture s'arrête avec un message clair, sans planter."""
        fiche = self.lire(ClientSature(3, reponse()))
        self.assertEqual(fiche["etat"], "erreur")
        self.assertIn("indisponible", fiche["message"])


class TestRelectureAissatou(unittest.TestCase):
    """Les 3 corrections demandées par Aïssatou dans la relecture de la PR #57."""

    # Des textes corrects pour l'alerte du beurre (mêmes chiffres que la facture)
    TEXTES_IA = {"id": 1, "alerte": "Beurre : 8,20 → 9,30 €/kg, +13,4 %", "doutes": "Même qualité ?",
                 "message_negociation": "Bonjour, votre prix passe de 8,20 €/kg à 9,30 €/kg. Un geste ? "
                                        "Cordialement, Fournil Test"}

    # ---------- 1. Le boulanger n'attend pas l'IA ----------

    def test_validation_cree_les_alertes_sans_ia(self):
        """Valider crée l'alerte avec les textes modèles : l'IA n'est pas appelée avant la réponse."""
        supabase, base = fausse_base(lignes_facture=list(HISTORIQUE))
        document = documents.enregistrer_envoi(base, "facture", "photo.jpeg", None)
        documents.lire_document(base, document["id"], photo(), AgentLecture(FauxClient(reponse())))
        resultat, facture = documents.valider_document(base, document["id"], "valider")
        self.assertEqual(resultat["nb_alertes"], 1)
        self.assertFalse(supabase.tables["alertes"][0]["redaction_ia_conservee"])
        self.assertEqual(facture["id"], document["id"])  # pour la rédaction en arrière-plan

    def test_redaction_en_arriere_plan_remplace_les_modeles(self):
        """L'IA rédige ensuite : ses textes, vérifiés, remplacent les textes modèles."""
        supabase, base, _ = creer()  # alertes créées avec les textes modèles
        boulangerie = supabase.tables["boulangeries"][0]
        nombre = alertes.rediger_alertes(base, boulangerie, FACTURE, AgentRedaction(FauxRedacteur([self.TEXTES_IA])))
        beurre = supabase.tables["alertes"][0]
        self.assertEqual(nombre, 1)
        self.assertEqual(beurre["doutes"], "Même qualité ?")
        self.assertTrue(beurre["redaction_ia_conservee"])

    def test_redaction_en_panne_garde_les_modeles(self):
        """IA ou base en panne en arrière-plan : aucune erreur, les textes modèles restent."""
        supabase, base, _ = creer()
        boulangerie = supabase.tables["boulangeries"][0]
        avant = [dict(a) for a in supabase.tables["alertes"]]
        self.assertEqual(alertes.rediger_alertes(base, boulangerie, FACTURE,
                                                 AgentRedaction(FauxRedacteur(RuntimeError("IA saturée")))), 0)
        supabase.en_panne = True
        self.assertEqual(alertes.rediger_alertes(base, boulangerie, FACTURE,
                                                 AgentRedaction(FauxRedacteur([self.TEXTES_IA]))), 0)
        self.assertEqual(supabase.tables["alertes"], avant)

    # ---------- 2. Rien ne se perd si la base coupe ----------

    def test_coupure_puis_revalidation(self):
        """La base coupe avant les alertes : le document reste à valider, revalider ne double rien."""
        supabase, base = fausse_base(lignes_facture=list(HISTORIQUE))
        document = documents.enregistrer_envoi(base, "facture", "photo.jpeg", None)
        documents.lire_document(base, document["id"], photo(), AgentLecture(FauxClient(reponse())))

        def coupure_sur_les_alertes():
            """Les prix passent ; la base coupe au moment d'enregistrer les alertes."""
            if not supabase.tables.get("alertes") and any(l.get("document_id") == document["id"]
                                                          for l in supabase.tables["lignes_facture"]):
                raise httpx.ConnectError("coupure")
        supabase.avant_ajout = coupure_sur_les_alertes
        with self.assertRaises(documents.ErreurBase):
            documents.valider_document(base, document["id"], "valider")
        self.assertEqual(supabase.tables["documents"][-1]["statut"], "en_attente")  # pas « validee »

        supabase.avant_ajout = None  # la base revient : le boulanger revalide
        resultat, _ = documents.valider_document(base, document["id"], "valider")
        nouvelles = [l for l in supabase.tables["lignes_facture"] if l.get("document_id") == document["id"]]
        self.assertEqual((resultat["statut"], resultat["nb_alertes"]), ("validee", 1))
        self.assertEqual(len(nouvelles), 2)  # beurre et levure, une seule fois
        self.assertEqual(len(supabase.tables["alertes"]), 1)

    # ---------- 3. Lecture interrompue ----------

    def test_redemarrage_passe_les_lectures_en_erreur(self):
        """Au démarrage, une lecture perdue devient « erreur » ; une lecture qui finit la remplace."""
        supabase, base = fausse_base(lignes_facture=list(HISTORIQUE))
        perdu = documents.enregistrer_envoi(base, "facture", "photo.jpeg", None)
        self.assertEqual(documents.marquer_lectures_interrompues(base), 1)
        fiche = documents.fiche_document(base.lire("documents", id=f"eq.{perdu['id']}")[0])
        self.assertEqual((fiche["etat"], fiche["message"]), ("erreur", documents.MESSAGE_INTERROMPUE))
        # La lecture se termine malgré tout : son résultat remplace l'erreur
        documents.lire_document(base, perdu["id"], photo(), AgentLecture(FauxClient(reponse())))
        self.assertEqual(documents.fiche_document(base.lire("documents", id=f"eq.{perdu['id']}")[0])["etat"],
                         "a_valider")

    def test_serveur_demarre_sans_base(self):
        """Base injoignable au démarrage : le serveur démarre quand même.

        Choix : on remplace obtenir_base par une base en panne. Sans cela, le
        test lirait la vraie base Supabase si le .env contient ses clés.
        """
        en_panne = mock.patch("main.obtenir_base", side_effect=documents.ErreurBase("base injoignable"))
        with en_panne as obtenir, TestClient(app) as web:  # « with » lance le démarrage (lifespan)
            self.assertEqual(web.get("/health").status_code, 200)
        obtenir.assert_called_once()  # le contrôle des lectures a bien été tenté

    def test_lecture_de_plus_de_10_minutes(self):
        """Filet de secours : « lecture » depuis plus de 10 minutes s'affiche en erreur."""
        document = {"id": 1, "statut": "en_attente", "lignes_lues": None, "type_document": "facture",
                    "created_at": "2026-12-17T18:00:00+00:00"}
        a_9_min = datetime(2026, 12, 17, 18, 9, tzinfo=timezone.utc)
        a_11_min = datetime(2026, 12, 17, 18, 11, tzinfo=timezone.utc)
        self.assertEqual(documents.fiche_document(document, a_9_min)["etat"], "lecture")
        self.assertEqual(documents.fiche_document(document, a_11_min)["etat"], "erreur")


if __name__ == "__main__":
    unittest.main()
