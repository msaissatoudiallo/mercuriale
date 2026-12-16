"""
Tests des calculs de prix (ticket #20).

Lancer depuis le dossier backend/ :
    python -m unittest discover tests

Les exemples reprennent les données de démonstration des CMO
(facture Grossiste Leduc, devis Crèmerie du Bocage).
"""

import unittest
from datetime import date

from calculs import (
    calculer_alertes,
    est_doublon,
    meme_produit,
    nom_propre,
    normaliser_document,
    normaliser_ligne,
)


def ligne_beurre(**changements):
    """30 plaques de beurre de 2 kg à 16,40 € : 492 € HT."""
    ligne = {
        "libelle_exact": "PLAQ BEUR TOUR 82% 2KG",
        "produit": "Beurre de tourage 82 %",
        "quantite": 30,
        "prix_unitaire_ht": 16.40,
        "montant_ht": 492.00,
        "poids_ou_volume_unitaire": 2,
        "unite_contenance": "kg",
        "nb_unites_par_colis": 1,
        "unite_base": "kg",
        "confiance": 1,
    }
    ligne.update(changements)
    return ligne


class PrixAuKilo(unittest.TestCase):

    def test_beurre_leduc(self):
        l = normaliser_ligne(ligne_beurre(), "facture")
        self.assertEqual(l["prix_par_unite_base"], 8.2)   # 492 € ÷ 60 kg
        self.assertEqual(l["quantite_base"], 60)
        self.assertFalse(l["doute"])

    def test_contenance_en_grammes(self):
        l = normaliser_ligne(ligne_beurre(quantite=10, prix_unitaire_ht=4.5, montant_ht=45,
                                          poids_ou_volume_unitaire=500, unite_contenance="g"), "facture")
        self.assertEqual(l["prix_par_unite_base"], 9.0)   # 45 € ÷ (10 × 0,5 kg)

    def test_colis_de_plusieurs_unites(self):
        # 2 cartons de 12 briques de 1 L à 38,40 € le carton
        l = normaliser_ligne({"produit": "Crème 35 %", "quantite": 2, "prix_unitaire_ht": 38.4, "montant_ht": 76.8,
                              "poids_ou_volume_unitaire": 1, "unite_contenance": "L", "nb_unites_par_colis": 12,
                              "unite_base": "L", "confiance": 1}, "facture")
        self.assertEqual(l["prix_par_unite_base"], 3.2)   # 76,80 € ÷ 24 L

    def test_chiffres_en_texte_avec_virgule(self):
        l = normaliser_ligne(ligne_beurre(prix_unitaire_ht="16,40", montant_ht="492,00"), "facture")
        self.assertEqual(l["prix_par_unite_base"], 8.2)

    def test_remise_de_pied_de_facture(self):
        doc = normaliser_document({"fournisseur": "Leduc", "date": "2026-11-18", "remise_pied_pct": 10,
                                   "lignes": [ligne_beurre()]}, "facture", aujourd_hui=date(2026, 11, 20))
        self.assertEqual(doc["lignes"][0]["prix_par_unite_base"], 7.38)   # 8,20 € − 10 %
        self.assertIn("Remise de 10 %", doc["informations"][0])

    def test_remise_impossible_ignoree(self):
        doc = normaliser_document({"fournisseur": "Leduc", "date": "2026-11-18", "remise_pied_pct": 80,
                                   "lignes": [ligne_beurre()]}, "facture", aujourd_hui=date(2026, 11, 20))
        self.assertEqual(doc["lignes"][0]["prix_par_unite_base"], 8.2)


class LignesAVerifier(unittest.TestCase):

    def test_montant_incoherent(self):
        l = normaliser_ligne(ligne_beurre(montant_ht=500), "facture")
        self.assertTrue(l["doute"])
        self.assertIn("quantité × prix ≠ montant", l["motif_doute"])

    def test_petit_ecart_tolere(self):
        # 1 centime d'écart (arrondi sur la facture) : pas de doute
        l = normaliser_ligne(ligne_beurre(montant_ht=492.01), "facture")
        self.assertFalse(l["doute"])

    def test_contenance_manquante_sur_un_sac(self):
        l = normaliser_ligne({"libelle_exact": "FARINE T65 SAC", "produit": "Farine T65", "quantite": 10,
                              "prix_unitaire_ht": 20.25, "montant_ht": 202.5, "unite_base": "unite",
                              "confiance": 1}, "facture")
        self.assertTrue(l["doute"])
        self.assertIn("contenance manquante", l["motif_doute"])
        self.assertIsNone(l["prix_par_unite_base"])

    def test_lecture_incertaine(self):
        l = normaliser_ligne(ligne_beurre(confiance=0.6), "facture")
        self.assertIn("lecture incertaine", l["motif_doute"])

    def test_chiffre_illisible_sur_facture(self):
        l = normaliser_ligne(ligne_beurre(montant_ht=None), "facture")
        self.assertIn("chiffre illisible", l["motif_doute"])

    def test_photo_floue(self):
        doc = normaliser_document({"fournisseur": "Leduc", "date": "2026-11-18", "qualite_image": "floue",
                                   "lignes": [ligne_beurre()]}, "facture", aujourd_hui=date(2026, 11, 20))
        self.assertEqual(doc["qualite_image"], "floue")
        self.assertTrue(doc["lignes"][0]["doute"])
        self.assertIn("photo floue", doc["lignes"][0]["motif_doute"])

    def test_date_absente(self):
        doc = normaliser_document({"fournisseur": "Leduc", "lignes": [ligne_beurre()]}, "facture",
                                  aujourd_hui=date(2026, 12, 16))
        self.assertEqual(doc["date_document"], "2026-12-16")
        self.assertTrue(any("Date absente" in a for a in doc["avertissements"]))

    def test_date_de_plus_de_4_mois(self):
        doc = normaliser_document({"fournisseur": "Leduc", "date": "2026-05-01", "lignes": [ligne_beurre()]},
                                  "facture", aujourd_hui=date(2026, 12, 16))
        self.assertTrue(any("plus de 4 mois" in a for a in doc["avertissements"]))

    def test_date_dans_le_futur(self):
        doc = normaliser_document({"fournisseur": "Leduc", "date": "2027-01-15", "lignes": [ligne_beurre()]},
                                  "facture", aujourd_hui=date(2026, 12, 16))
        self.assertTrue(any("futur" in a for a in doc["avertissements"]))


class NomsEtDoublons(unittest.TestCase):

    def test_nom_en_majuscules(self):
        self.assertEqual(nom_propre("GROSSISTE LEDUC"), "Grossiste Leduc")
        self.assertEqual(nom_propre("MOULIN DE LA VALLEE SAS"), "Moulin de la Vallee SAS")

    def test_nom_deja_correct(self):
        self.assertEqual(nom_propre("Crèmerie du Bocage"), "Crèmerie du Bocage")

    def test_doublon(self):
        existants = [{"fournisseur_id": 1, "numero_document": "F-2026-1042", "statut": "validee"}]
        self.assertTrue(est_doublon({"fournisseur_id": 1, "numero_document": "F-2026-1042"}, existants))
        self.assertFalse(est_doublon({"fournisseur_id": 1, "numero_document": "F-2026-1099"}, existants))
        self.assertFalse(est_doublon({"fournisseur_id": 2, "numero_document": "F-2026-1042"}, existants))
        self.assertFalse(est_doublon({"fournisseur_id": 1, "numero_document": None}, existants))

    def test_document_refuse_pas_un_doublon(self):
        existants = [{"fournisseur_id": 1, "numero_document": "F-1", "statut": "refusee"}]
        self.assertFalse(est_doublon({"fournisseur_id": 1, "numero_document": "F-1"}, existants))


class RapprochementProduits(unittest.TestCase):

    def test_meme_beurre_ecrit_autrement(self):
        self.assertTrue(meme_produit({"produit": "Beurre de tourage 82 %", "unite_base": "kg"},
                                     {"produit": "Beurre tourage 82% plaque 2 kg", "unite_base": "kg"}))

    def test_jamais_beurre_et_creme(self):
        self.assertFalse(meme_produit({"produit": "Beurre 82 %"}, {"produit": "Crème 35 %"}))

    def test_unites_differentes(self):
        self.assertFalse(meme_produit({"produit": "Crème 35 %", "unite_base": "L"},
                                      {"produit": "Crème 35 %", "unite_base": "kg"}))


class Alertes(unittest.TestCase):
    """Scénario de la démo des CMO : beurre payé 8,20 €/kg le 24/10 chez Leduc,
    nouvelle facture le 18/11 à 8,90 €/kg, devis Crèmerie du Bocage à 8,35 €/kg le 08/11."""

    def setUp(self):
        self.ancienne = {"id": 1, "fournisseur_id": 1, "fournisseur": "Grossiste Leduc", "date_document": "2026-10-24",
                         "produit": "Beurre de tourage 82 %", "unite_base": "kg",
                         "prix_par_unite_base": 8.2, "quantite_base": 60}
        self.nouvelle_ligne = {"produit": "Beurre de tourage 82 %", "libelle_exact": "PLAQ BEUR TOUR 82% 2KG",
                               "unite_base": "kg", "prix_par_unite_base": 8.9, "quantite_base": 60}
        self.document = {"fournisseur_id": 1, "fournisseur": "Grossiste Leduc", "numero_document": "F-2026-1101",
                         "date_document": "2026-11-18", "lignes": [self.nouvelle_ligne]}
        self.lignes_facture = [self.ancienne, {**self.nouvelle_ligne, "id": 2, "fournisseur_id": 1,
                                               "fournisseur": "Grossiste Leduc", "date_document": "2026-11-18"}]
        self.devis_bocage = {"fournisseur_id": 2, "fournisseur": "Crèmerie du Bocage", "date_document": "2026-11-08",
                             "produit": "Beurre de tourage 82% plaque 2 kg", "unite_base": "kg",
                             "prix_par_unite_base": 8.35}

    def test_hausse_et_moins_cher_ailleurs(self):
        alertes = calculer_alertes(self.document, self.lignes_facture, [self.devis_bocage])
        self.assertEqual(len(alertes), 1)
        a = alertes[0]
        self.assertEqual(a["type_alerte"], "hausse_et_moins_cher_ailleurs")
        self.assertEqual(a["ancien_prix"], 8.2)
        self.assertEqual(a["variation_pct"], 8.5)         # (8,90 − 8,20) ÷ 8,20
        self.assertEqual(a["quantite_30j"], 120)          # 60 kg le 24/10 + 60 kg le 18/11
        self.assertEqual(a["impact_mensuel"], 84)         # 0,70 € × 120 kg
        self.assertEqual(a["fournisseur_moins_cher"], "Crèmerie du Bocage")
        self.assertEqual(a["ecart_pct"], 6.6)             # (8,90 − 8,35) ÷ 8,35
        self.assertEqual(a["economie_mensuelle"], 66)     # 0,55 € × 120 kg
        self.assertEqual(a["textes"]["variation"], "+8,5 %")
        self.assertEqual(a["textes"]["nouveau_prix"], "8,90 €/kg")
        self.assertEqual(a["textes"]["date_ancien_prix"], "24/10/2026")

    def test_hausse_seule(self):
        alertes = calculer_alertes(self.document, self.lignes_facture, [])
        self.assertEqual(alertes[0]["type_alerte"], "hausse")
        self.assertIsNone(alertes[0]["fournisseur_moins_cher"])

    def test_petite_hausse_pas_d_alerte(self):
        self.nouvelle_ligne["prix_par_unite_base"] = 8.3   # +1,2 %
        self.assertEqual(calculer_alertes(self.document, [self.ancienne], []), [])

    def test_hausse_de_4_pourcent_qui_coute_peu(self):
        # +4 % mais seulement 1 kg acheté sur le mois : moins de 5 €/mois → pas d'alerte
        self.ancienne["quantite_base"] = 1
        self.nouvelle_ligne["prix_par_unite_base"] = 8.53
        self.assertEqual(calculer_alertes(self.document, [self.ancienne], []), [])

    def test_hausse_de_9_pourcent_meme_si_elle_coute_peu(self):
        # au-delà de 8 %, on prévient même pour un petit montant (seuil fort des CMO)
        self.ancienne["quantite_base"] = 1
        self.nouvelle_ligne["prix_par_unite_base"] = 8.94
        alertes = calculer_alertes(self.document, [self.ancienne], [])
        self.assertEqual(alertes[0]["type_alerte"], "hausse")

    def test_devis_expire_ignore(self):
        self.devis_bocage["date_fin_validite"] = "2026-11-10"   # expiré avant la facture du 18/11
        alertes = calculer_alertes(self.document, self.lignes_facture, [self.devis_bocage])
        self.assertEqual(alertes[0]["type_alerte"], "hausse")

    def test_devis_trop_ancien_ignore(self):
        self.devis_bocage["date_document"] = "2026-09-01"       # plus de 30 jours avant
        alertes = calculer_alertes(self.document, self.lignes_facture, [self.devis_bocage])
        self.assertEqual(alertes[0]["type_alerte"], "hausse")

    def test_devis_du_meme_fournisseur_ignore(self):
        self.devis_bocage["fournisseur_id"] = 1
        alertes = calculer_alertes(self.document, self.lignes_facture, [self.devis_bocage])
        self.assertEqual(alertes[0]["type_alerte"], "hausse")

    def test_devis_promo_ignore(self):
        # Une promo temporaire ne se compare pas à un prix habituel
        self.devis_bocage["type_prix"] = "promo"
        alertes = calculer_alertes(self.document, self.lignes_facture, [self.devis_bocage])
        self.assertEqual(alertes[0]["type_alerte"], "hausse")

    def test_devis_au_cours_compare(self):
        # Un prix « au cours » (comme le beurre) reste comparé
        self.devis_bocage["type_prix"] = "au_cours"
        alertes = calculer_alertes(self.document, self.lignes_facture, [self.devis_bocage])
        self.assertEqual(alertes[0]["type_alerte"], "hausse_et_moins_cher_ailleurs")

    def test_premier_achat_sans_historique(self):
        # Pas d'ancien prix : pas de hausse possible, seulement « moins cher ailleurs »
        alertes = calculer_alertes(self.document, self.lignes_facture[1:], [self.devis_bocage])
        self.assertEqual(alertes[0]["type_alerte"], "moins_cher_ailleurs")
        self.assertIsNone(alertes[0]["variation_pct"])


if __name__ == "__main__":
    unittest.main()
