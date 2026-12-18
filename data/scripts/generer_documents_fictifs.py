"""Génère les factures et devis fictifs du ticket #27.

Chaque document imite ce que l'agent de lecture (#18) produirait dans
`documents.lignes_lues` (schéma `docs/BASE_DE_DONNEES.md`, PR #34). Les prix
sont ancrés sur `data/SOURCES_PRIX.md` (#5) quand une source réelle existe
(Transgourmet, Promocash) ; sinon ils sont estimés dans une fourchette
plausible et marqués `source_type = simule` (#29).

Sortie :
- un fichier JSON par document dans data/documents_fictifs/
- des lignes dérivées ajoutées à data/schema/releves_prix.csv
"""

import csv
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_DOCUMENTS = RACINE / "documents_fictifs"
FICHIER_RELEVES = RACINE / "schema" / "releves_prix.csv"

FOURNISSEURS = {
    "moulin-de-la-vallee": "Moulin de la Vallée",
    "back-europ": "Back Europ",
    "transgourmet": "Transgourmet",
    "metro": "Metro",
    "promocash": "Promocash",
    "ducreux": "Ducreux",
    "gabopla": "Gabopla",
}

# Chaque document : type, fournisseur, numéro, date, puis les lignes brutes
# (avant calcul). `prix_colis_declare` est le prix tel qu'il apparaît sur le
# document, dans l'unité déclarée par `ht_ou_ttc_source`.
DOCUMENTS = [
    # --- Factures : Moulin de la Vallée, farine T55, hausse qui doit déclencher l'alerte ---
    dict(id="facture_2026-09-05_moulin-vallee", type_document="facture",
         fournisseur_slug="moulin-de-la-vallee", numero_document="MV-2026-09-014",
         date_document="2026-09-05", lignes=[
             dict(libelle_exact="Farine T55, sac de 25kg", produit="Farine T55",
                  product_id="farine-t55-standard", quantite=1,
                  poids_ou_volume_unitaire=25, unite_contenance="kg", nb_unites_par_colis=1,
                  prix_colis_declare=20.50, ht_ou_ttc_source="TTC", taux_tva=0.055,
                  confiance=0.97, doute=False, motif_doute=None),
         ]),
    dict(id="facture_2026-10-05_moulin-vallee", type_document="facture",
         fournisseur_slug="moulin-de-la-vallee", numero_document="MV-2026-10-021",
         date_document="2026-10-05", lignes=[
             dict(libelle_exact="Farine T55, sac de 25kg", produit="Farine T55",
                  product_id="farine-t55-standard", quantite=1,
                  poids_ou_volume_unitaire=25, unite_contenance="kg", nb_unites_par_colis=1,
                  prix_colis_declare=20.76, ht_ou_ttc_source="TTC", taux_tva=0.055,
                  confiance=0.75, doute=True, motif_doute="écriture peu lisible sur la photo"),
         ]),
    dict(id="facture_2026-11-05_moulin-vallee", type_document="facture",
         fournisseur_slug="moulin-de-la-vallee", numero_document="MV-2026-11-033",
         date_document="2026-11-05", lignes=[
             dict(libelle_exact="Farine T55, sac de 25kg", produit="Farine T55",
                  product_id="farine-t55-standard", quantite=1,
                  poids_ou_volume_unitaire=25, unite_contenance="kg", nb_unites_par_colis=1,
                  prix_colis_declare=25.58, ht_ou_ttc_source="TTC", taux_tva=0.055,
                  confiance=0.96, doute=False, motif_doute=None),
         ]),
    # --- Factures : Back Europ, beurre tourage AOP, hausse modérée (sous le seuil d'alerte) ---
    dict(id="facture_2026-10-12_back-europ", type_document="facture",
         fournisseur_slug="back-europ", numero_document="BE-26-4471",
         date_document="2026-10-12", lignes=[
             dict(libelle_exact="Beurre de tourage AOP, carton 20kg", produit="Beurre de tourage",
                  product_id="beurre-tourage-aop", quantite=1,
                  poids_ou_volume_unitaire=20, unite_contenance="kg", nb_unites_par_colis=1,
                  prix_colis_declare=175.00, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.95, doute=False, motif_doute=None),
         ]),
    dict(id="facture_2026-11-12_back-europ", type_document="facture",
         fournisseur_slug="back-europ", numero_document="BE-26-4528",
         date_document="2026-11-12", lignes=[
             dict(libelle_exact="Beurre de tourage AOP, carton 20kg", produit="Beurre de tourage",
                  product_id="beurre-tourage-aop", quantite=1,
                  poids_ou_volume_unitaire=20, unite_contenance="kg", nb_unites_par_colis=1,
                  prix_colis_declare=179.60, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.95, doute=False, motif_doute=None),
         ]),
    # --- Factures : Transgourmet, crème 35%, ancrée sur le vrai prix (7,54 €HT/L, mars 2023) ---
    dict(id="facture_2026-10-01_transgourmet", type_document="facture",
         fournisseur_slug="transgourmet", numero_document="TG-F-2026-10-0612",
         date_document="2026-10-01", lignes=[
             dict(libelle_exact="Crème UHT 35% Debic, carton 12x1L", produit="Crème liquide 35%",
                  product_id="creme-liquide-35-standard", quantite=1,
                  poids_ou_volume_unitaire=1, unite_contenance="L", nb_unites_par_colis=12,
                  prix_colis_declare=90.00, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.98, doute=False, motif_doute=None),
         ]),
    dict(id="facture_2026-11-01_transgourmet", type_document="facture",
         fournisseur_slug="transgourmet", numero_document="TG-F-2026-11-0734",
         date_document="2026-11-01", lignes=[
             dict(libelle_exact="Crème UHT 35% Debic, carton 12x1L", produit="Crème liquide 35%",
                  product_id="creme-liquide-35-standard", quantite=1,
                  poids_ou_volume_unitaire=1, unite_contenance="L", nb_unites_par_colis=12,
                  prix_colis_declare=93.00, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.98, doute=False, motif_doute=None),
         ]),
    # --- Facture : Metro, œufs catégorie A ---
    dict(id="facture_2026-11-08_metro", type_document="facture",
         fournisseur_slug="metro", numero_document="MET-2026-11-9981",
         date_document="2026-11-08", lignes=[
             dict(libelle_exact="Œufs catégorie A, boîte de 360", produit="Œufs catégorie A",
                  product_id="oeufs-cat-a-standard", quantite=1,
                  poids_ou_volume_unitaire=1, unite_contenance="unite", nb_unites_par_colis=360,
                  prix_colis_declare=165.00, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.93, doute=False, motif_doute=None),
         ]),

    # --- Devis : Promocash (hors liste actuelle), ancré sur l'offre réelle Farine T55 ---
    dict(id="devis_2026-11-20_promocash", type_document="devis",
         fournisseur_slug="promocash", numero_document="PC-DEV-2026-7701",
         date_document="2026-11-20", lignes=[
             dict(libelle_exact="Farine de blé type 55, offre Caroline 1kg", produit="Farine T55",
                  product_id="farine-t55-standard", quantite=1,
                  poids_ou_volume_unitaire=1, unite_contenance="kg", nb_unites_par_colis=1,
                  prix_colis_declare=0.55, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.70, doute=True,
                  motif_doute="HT/TTC non précisé par la source (SOURCES_PRIX.md, note 2) : HT supposé",
                  type_prix="promo", date_fin_validite="2026-12-31"),
         ]),
    # --- Devis : Ducreux (hors liste actuelle, pas de prix public -> simulé) ---
    dict(id="devis_2026-11-15_ducreux", type_document="devis",
         fournisseur_slug="ducreux", numero_document="DUC-DEV-2026-0245",
         date_document="2026-11-15", lignes=[
             dict(libelle_exact="Beurre de tourage, carton 25kg", produit="Beurre de tourage",
                  product_id="beurre-tourage-standard", quantite=1,
                  poids_ou_volume_unitaire=25, unite_contenance="kg", nb_unites_par_colis=1,
                  prix_colis_declare=215.00, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.60, doute=True, motif_doute="prix estimé, Ducreux ne publie aucun prix (SOURCES_PRIX.md)",
                  type_prix="habituel", date_fin_validite="2027-02-15"),
         ]),
    # --- Devis : Metro (fournisseur actuel), nouveau produit (sucre) ---
    dict(id="devis_2026-11-18_metro", type_document="devis",
         fournisseur_slug="metro", numero_document="MET-DEV-2026-3310",
         date_document="2026-11-18", lignes=[
             dict(libelle_exact="Sucre blanc cristallisé, sac 25kg", produit="Sucre blanc",
                  product_id="sucre-blanc-standard", quantite=1,
                  poids_ou_volume_unitaire=25, unite_contenance="kg", nb_unites_par_colis=1,
                  prix_colis_declare=21.00, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.90, doute=False, motif_doute=None,
                  type_prix="habituel", date_fin_validite="2027-01-31"),
         ]),
    # --- Devis : Back Europ (fournisseur actuel), nouveau produit (crème) -> simulé ---
    dict(id="devis_2026-11-10_back-europ", type_document="devis",
         fournisseur_slug="back-europ", numero_document="BE-DEV-2026-1187",
         date_document="2026-11-10", lignes=[
             dict(libelle_exact="Crème liquide 35%, carton 12x1L", produit="Crème liquide 35%",
                  product_id="creme-liquide-35-standard", quantite=1,
                  poids_ou_volume_unitaire=1, unite_contenance="L", nb_unites_par_colis=12,
                  prix_colis_declare=84.00, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.60, doute=True, motif_doute="prix estimé, Back Europ ne publie aucun prix (SOURCES_PRIX.md)",
                  type_prix="habituel", date_fin_validite="2027-02-10"),
         ]),
    # --- Devis : Gabopla (hors liste actuelle), moins cher que Back Europ sur le même produit ---
    dict(id="devis_2026-11-22_gabopla", type_document="devis",
         fournisseur_slug="gabopla", numero_document="GAB-DEV-2026-0592",
         date_document="2026-11-22", lignes=[
             dict(libelle_exact="Beurre de tourage AOP, carton 20kg", produit="Beurre de tourage",
                  product_id="beurre-tourage-aop", quantite=1,
                  poids_ou_volume_unitaire=20, unite_contenance="kg", nb_unites_par_colis=1,
                  prix_colis_declare=170.00, ht_ou_ttc_source="HT", taux_tva=0.055,
                  confiance=0.60, doute=True, motif_doute="prix estimé, Gabopla ne publie aucun prix (SOURCES_PRIX.md)",
                  type_prix="au_cours", date_fin_validite="2027-02-22"),
         ]),
]


def calculer_ligne(ligne: dict) -> dict:
    """Ajoute montant_ht, quantite_base et prix_par_unite_base à une ligne brute."""
    ligne = dict(ligne)
    prix_declare = ligne.pop("prix_colis_declare")
    if ligne["ht_ou_ttc_source"] == "TTC":
        prix_colis_ht = round(prix_declare / (1 + ligne["taux_tva"]), 4)
    else:
        prix_colis_ht = prix_declare
    ligne["prix_unitaire_ht"] = prix_colis_ht
    ligne["montant_ht"] = round(ligne["quantite"] * prix_colis_ht, 2)
    quantite_base = ligne["quantite"] * ligne["nb_unites_par_colis"] * ligne["poids_ou_volume_unitaire"]
    ligne["unite_base"] = ligne["unite_contenance"]
    ligne["quantite_base"] = quantite_base
    ligne["prix_par_unite_base"] = round(ligne["montant_ht"] / quantite_base, 4)
    return ligne


def construire_document(doc: dict) -> dict:
    return {
        "type_document": doc["type_document"],
        "fournisseur_nom": FOURNISSEURS[doc["fournisseur_slug"]],
        "fournisseur_slug": doc["fournisseur_slug"],
        "numero_document": doc["numero_document"],
        "date_document": doc["date_document"],
        "demo": True,
        "lignes": [calculer_ligne(l) for l in doc["lignes"]],
    }


def ligne_vers_releve_prix(doc_id: str, document: dict, ligne: dict) -> dict:
    source_type = "facture_boulanger" if document["type_document"] == "facture" else ligne.get(
        "_source_type_devis", "catalogue_fournisseur"
    )
    return {
        "observation_id": f"{doc_id}-L1",
        "supplier_id": document["fournisseur_slug"],
        "product_id": ligne["product_id"],
        "libelle_brut": ligne["libelle_exact"],
        "date_observation": document["date_document"],
        "source_type": source_type,
        "type_prix": ligne.get("type_prix", "habituel"),
        "source_reference": f"{doc_id}.json",
        "conditionnement_libelle": f"{ligne['nb_unites_par_colis']}x{ligne['poids_ou_volume_unitaire']}{ligne['unite_contenance']}",
        "quantite_conditionnement": ligne["nb_unites_par_colis"] * ligne["poids_ou_volume_unitaire"],
        "unite_conditionnement": ligne["unite_contenance"],
        "prix_conditionnement": ligne["prix_unitaire_ht"],
        "ht_ou_ttc_source": ligne["ht_ou_ttc_source"],
        "taux_tva": ligne["taux_tva"],
        "prix_unitaire_ht": ligne["prix_par_unite_base"],
        "devise": "EUR",
        "date_fin_validite": ligne.get("date_fin_validite", ""),
    }


# Fournisseurs sans prix public (SOURCES_PRIX.md) : les devis non ancrés sur une
# vraie source sont marqués `simule`.
FOURNISSEURS_SANS_PRIX_PUBLIC = {"ducreux", "gabopla", "back-europ"}


def main():
    DOSSIER_DOCUMENTS.mkdir(parents=True, exist_ok=True)
    lignes_csv = []

    for doc in DOCUMENTS:
        document = construire_document(doc)
        chemin = DOSSIER_DOCUMENTS / f"{doc['id']}.json"
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump(document, f, ensure_ascii=False, indent=2)

        for ligne in document["lignes"]:
            if document["type_document"] == "devis" and document["fournisseur_slug"] in FOURNISSEURS_SANS_PRIX_PUBLIC:
                ligne["_source_type_devis"] = "simule"
            lignes_csv.append(ligne_vers_releve_prix(doc["id"], document, ligne))

    with open(FICHIER_RELEVES, "r", encoding="utf-8", newline="") as f:
        entetes = next(csv.reader(f))

    with open(FICHIER_RELEVES, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=entetes)
        for ligne in lignes_csv:
            writer.writerow(ligne)

    print(f"{len(DOCUMENTS)} documents écrits dans {DOSSIER_DOCUMENTS}")
    print(f"{len(lignes_csv)} lignes ajoutées à {FICHIER_RELEVES}")


if __name__ == "__main__":
    main()
