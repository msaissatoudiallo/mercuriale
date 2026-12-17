"""Scénarios meilleur, pire et moyen fournisseur (ticket #28).

Lit la base de prix simulée (data/schema/prix_simules_2ans.csv, ticket #30) et
calcule, pour chaque produit, ce que coûterait le même panier d'achats mensuel
selon le fournisseur choisi :

- meilleur_chaque_mois : chaque mois, le fournisseur le moins cher (limite haute
  de l'économie : en pratique, un boulanger ne change pas de fournisseur tous les mois) ;
- meilleur_fixe : toujours le même fournisseur, celui qui est le moins cher en
  moyenne sur la période (scénario réaliste) ;
- moyen : la moyenne des fournisseurs, chaque mois ;
- pire_fixe : toujours le fournisseur le plus cher en moyenne.

Le meilleur fournisseur n'est pas le même pour tous les produits : le total du
panier « meilleur fixe » suppose donc plusieurs fournisseurs. Le script calcule
aussi le cas d'un seul fournisseur pour tout le panier
(data/resultats/scenarios_un_seul_fournisseur.csv).

L'économie est comparée au fournisseur moyen. Elle reflète les niveaux de prix
supposés dans la base simulée : c'est un ordre de grandeur, pas une mesure.

Utilise seulement la bibliothèque standard de Python.
"""

import csv
from collections import defaultdict
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER_PRIX = RACINE / "schema" / "prix_simules_2ans.csv"
FICHIER_SORTIE = RACINE / "resultats" / "scenarios_fournisseurs.csv"
FICHIER_UN_SEUL = RACINE / "resultats" / "scenarios_un_seul_fournisseur.csv"

# Panier d'achats mensuel d'une petite boulangerie-pâtisserie, dans l'unité de
# référence de chaque produit (data/schema/produits.csv).
# HYPOTHÈSES à remplacer par les réponses de l'interview du boulanger.
PANIER_MENSUEL = {
    "farine-t55-standard": 3000,        # kg
    "beurre-tourage-aop": 250,          # kg
    "oeufs-cat-a-standard": 3000,       # unités
    "creme-liquide-35-standard": 150,   # L
    "sucre-blanc-standard": 400,        # kg
}


def lire_prix():
    """Renvoie prix[produit][mois][fournisseur] = prix unitaire HT."""
    prix = defaultdict(lambda: defaultdict(dict))
    with open(FICHIER_PRIX, encoding="utf-8", newline="") as f:
        for ligne in csv.DictReader(f):
            prix[ligne["product_id"]][ligne["date_observation"]][ligne["supplier_id"]] = float(
                ligne["prix_unitaire_ht"]
            )
    return prix


def scenarios_produit(prix_par_mois, quantite):
    """Coût total sur la période pour chaque scénario, et les fournisseurs retenus."""
    mois = sorted(prix_par_mois)
    fournisseurs = sorted({f for m in mois for f in prix_par_mois[m]})
    moyenne_fournisseur = {
        f: sum(prix_par_mois[m][f] for m in mois) / len(mois) for f in fournisseurs
    }
    meilleur = min(moyenne_fournisseur, key=moyenne_fournisseur.get)
    pire = max(moyenne_fournisseur, key=moyenne_fournisseur.get)

    couts = {
        "meilleur_chaque_mois": sum(min(prix_par_mois[m].values()) for m in mois) * quantite,
        "meilleur_fixe": sum(prix_par_mois[m][meilleur] for m in mois) * quantite,
        "moyen": sum(sum(prix_par_mois[m].values()) / len(prix_par_mois[m]) for m in mois) * quantite,
        "pire_fixe": sum(prix_par_mois[m][pire] for m in mois) * quantite,
    }
    return couts, meilleur, pire, len(mois)


def un_seul_fournisseur(prix):
    """Coût mensuel moyen du panier complet acheté chez un seul fournisseur."""
    couts = defaultdict(float)
    nb_mois = 0
    for produit, quantite in PANIER_MENSUEL.items():
        if produit not in prix:
            continue
        nb_mois = len(prix[produit])
        for mois in prix[produit].values():
            for fournisseur, p in mois.items():
                couts[fournisseur] += p * quantite
    cout_mensuel = {f: c / nb_mois for f, c in couts.items()}
    moyen = sum(cout_mensuel.values()) / len(cout_mensuel)
    return [
        {
            "supplier_id": f,
            "cout_panier_mensuel": round(c, 2),
            "ecart_vs_moyenne_pct": round(100 * (c - moyen) / moyen, 1),
        }
        for f, c in sorted(cout_mensuel.items(), key=lambda x: x[1])
    ], moyen


def main():
    prix = lire_prix()
    lignes = []
    total = defaultdict(float)
    nb_mois = 0

    for produit, quantite in PANIER_MENSUEL.items():
        if produit not in prix:
            print(f"Absent de la base simulée, ignoré : {produit}")
            continue
        couts, meilleur, pire, nb_mois = scenarios_produit(prix[produit], quantite)
        for scenario, cout in couts.items():
            total[scenario] += cout
        moyen = couts["moyen"]
        lignes.append({
            "product_id": produit,
            "quantite_mensuelle": quantite,
            "meilleur_fournisseur": meilleur,
            "pire_fournisseur": pire,
            "cout_moyen_mensuel": round(moyen / nb_mois, 2),
            "economie_meilleur_fixe_pct": round(100 * (moyen - couts["meilleur_fixe"]) / moyen, 1),
            "economie_meilleur_chaque_mois_pct": round(100 * (moyen - couts["meilleur_chaque_mois"]) / moyen, 1),
            "surcout_pire_fixe_pct": round(100 * (couts["pire_fixe"] - moyen) / moyen, 1),
        })

    moyen = total["moyen"]
    lignes.append({
        "product_id": "TOTAL_PANIER",
        "quantite_mensuelle": "",
        "meilleur_fournisseur": "",
        "pire_fournisseur": "",
        "cout_moyen_mensuel": round(moyen / nb_mois, 2),
        "economie_meilleur_fixe_pct": round(100 * (moyen - total["meilleur_fixe"]) / moyen, 1),
        "economie_meilleur_chaque_mois_pct": round(100 * (moyen - total["meilleur_chaque_mois"]) / moyen, 1),
        "surcout_pire_fixe_pct": round(100 * (total["pire_fixe"] - moyen) / moyen, 1),
    })

    FICHIER_SORTIE.parent.mkdir(parents=True, exist_ok=True)
    with open(FICHIER_SORTIE, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(lignes[0].keys()))
        writer.writeheader()
        writer.writerows(lignes)

    for ligne in lignes:
        print(ligne)
    eco_mois = (moyen - total["meilleur_fixe"]) / nb_mois
    print(f"\nPanier moyen : {moyen / nb_mois:.0f} € HT par mois, sur {nb_mois} mois")
    print(f"Économie avec le meilleur fournisseur fixe : {eco_mois:.0f} € par mois, {12 * eco_mois:.0f} € par an")
    print(f"Résultats écrits dans {FICHIER_SORTIE}")

    lignes_un_seul, moyen_un_seul = un_seul_fournisseur(prix)
    with open(FICHIER_UN_SEUL, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(lignes_un_seul[0].keys()))
        writer.writeheader()
        writer.writerows(lignes_un_seul)
    meilleur = lignes_un_seul[0]
    eco = moyen_un_seul - meilleur["cout_panier_mensuel"]
    print(f"\nUn seul fournisseur pour tout le panier : le meilleur est {meilleur['supplier_id']}, "
          f"{meilleur['ecart_vs_moyenne_pct']} %, soit {eco:.0f} € par mois, {12 * eco:.0f} € par an")
    print(f"Résultats écrits dans {FICHIER_UN_SEUL}")


if __name__ == "__main__":
    main()
