"""Construit la base de prix simulée sur 2 ans (ticket #30).

Méthode décrite dans data/SOURCES_PRIX.md (#5) et data/BACKTEST_PRIX_SIMULES.md :
1. Une tendance de marché mensuelle par produit. Pour la farine, c'est la
   vraie série INSEE 011814700 (API BDM, sans clé). Pour les autres produits,
   aucune série historique publique n'existe : index relatif documenté
   (1.0 = niveau de référence fin décembre 2026).
2. Un niveau de base par fournisseur et par produit. **Aucun fournisseur n'a
   de prix réel vérifié sur plusieurs points** (SOURCES_PRIX.md) : chaque
   niveau est soit `estime` (aucune donnée réelle), soit `estime_informe`
   (une seule donnée réelle existe et sert de repère, sans être le niveau
   habituel exact — ex. Transgourmet crème, seul prix vérifié : une promo de
   mars 2023).
3. Un petit écart déterministe (pas de vrai hasard, reproductible) par mois.

Toutes les lignes produites sont marquées `source_type = simule` : ce fichier
est une simulation sur 24 mois, pas une re-publication des points réels
(ceux-ci restent dans data/schema/releves_prix.csv et data/SOURCES_PRIX.md).

**L'écart entre fournisseurs calculé à partir de ce fichier reflète les
niveaux supposés dans `NIVEAUX_FOURNISSEURS`, pas une mesure** : voir les
limites dans data/BACKTEST_PRIX_SIMULES.md avant de le citer comme argument
commercial chiffré.

Sortie : data/schema/prix_simules_2ans.csv, au format de data/FORMAT_DONNEES.md.
"""

import csv
import hashlib
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER_SORTIE = RACINE / "schema" / "prix_simules_2ans.csv"

NB_MOIS = 24  # janvier 2025 -> décembre 2026, "2 à 3 ans" (ticket #30)
MOIS = [(2025 + (1 + i) // 13, (i % 12) + 1) for i in range(NB_MOIS)]  # (année, mois)

FOURNISSEURS_RETENUS = ["transgourmet", "metro", "promocash", "back-europ", "gabopla", "ducreux"]

# Vraie série mensuelle INSEE 011814700 (farine de céréales), récupérée sans
# clé sur l'API BDM le 17/12 :
# https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/011814700?startPeriod=2025-01
# Décembre 2026 n'est pas encore publié : on garde la valeur de novembre.
INDICE_INSEE_FARINE = {
    (2025, 1): 103.44, (2025, 2): 103.26, (2025, 3): 103.28, (2025, 4): 102.88,
    (2025, 5): 101.47, (2025, 6): 100.78, (2025, 7): 98.94, (2025, 8): 97.83,
    (2025, 9): 97.39, (2025, 10): 97.32, (2025, 11): 96.84, (2025, 12): 96.58,
    (2026, 1): 95.5, (2026, 2): 95.69, (2026, 3): 95.49, (2026, 4): 95.01,
    (2026, 5): 94.94, (2026, 6): 95.38, (2026, 7): 95.24, (2026, 8): 94.99,
    (2026, 9): 94.67, (2026, 10): 94.73, (2026, 11): 94.66, (2026, 12): 94.66,
}

# Niveau de base (EUR, dans l'unité de référence du produit) pour le DERNIER
# mois (décembre 2026), par fournisseur. Aucun fournisseur n'a de prix réel
# vérifié sur plusieurs points (SOURCES_PRIX.md) :
# - "estime_informe" : une seule donnée réelle existe et sert de repère
#   (ex. Transgourmet crème : seul prix vérifié, une promo de mars 2023 à
#   7,54 EUR/L — pas le niveau habituel exact, mais le seul ancrage dont on
#   dispose) ;
# - "estime" : aucune donnée réelle, fourchette plausible documentée dans
#   BACKTEST_PRIX_SIMULES.md (cohérence spécialiste/généraliste).
NIVEAUX_FOURNISSEURS = {
    "farine-t55-standard": {
        "promocash": ("estime_informe", 0.66), "metro": ("estime", 0.68), "transgourmet": ("estime", 0.70),
        "back-europ": ("estime", 0.80), "ducreux": ("estime", 0.78), "gabopla": ("estime", 0.79),
    },
    "beurre-tourage-aop": {
        "back-europ": ("estime", 8.85), "gabopla": ("estime", 8.50), "ducreux": ("estime", 8.70),
        "transgourmet": ("estime", 8.95), "metro": ("estime", 9.05), "promocash": ("estime", 9.10),
    },
    "oeufs-cat-a-standard": {
        "metro": ("estime", 0.46), "promocash": ("estime", 0.42), "transgourmet": ("estime", 0.44),
        "back-europ": ("estime", 0.47), "ducreux": ("estime", 0.46), "gabopla": ("estime", 0.45),
    },
    "creme-liquide-35-standard": {
        "transgourmet": ("estime_informe", 7.60), "back-europ": ("estime", 7.00), "metro": ("estime", 7.40),
        "promocash": ("estime", 7.35), "ducreux": ("estime", 7.10), "gabopla": ("estime", 7.05),
    },
    "sucre-blanc-standard": {
        "metro": ("estime", 0.84), "promocash": ("estime", 0.78), "transgourmet": ("estime", 0.82),
        "back-europ": ("estime", 0.88), "ducreux": ("estime", 0.86), "gabopla": ("estime", 0.87),
    },
}

TAUX_TVA = 0.055


def index_marche(product_id: str, m: int) -> float:
    """Index relatif de tendance marché, 1.0 = niveau de décembre 2026 (m = NB_MOIS - 1)."""
    if product_id == "sucre-blanc-standard":
        # Tendance réelle documentée : pic > 800 EUR/t en 2023, en baisse vers
        # le niveau de fin 2026 (FranceAgriMer Info'Sucre). Déclin linéaire.
        # Le point de départ (1.25 en janvier 2025) n'a pas de source précise
        # (les bulletins Info'Sucre donnent le prix mensuel, pas repris ici
        # faute de temps) : c'est une hypothèse de forme, pas une mesure.
        return 1.25 - (1.25 - 1.0) * (m / (NB_MOIS - 1))
    if product_id == "farine-t55-standard":
        # Vraie série INSEE (voir INDICE_INSEE_FARINE), ramenée à 1.0 = déc. 2026.
        annee, mois = MOIS[m]
        return INDICE_INSEE_FARINE[(annee, mois)] / INDICE_INSEE_FARINE[(2026, 12)]
    if product_id == "beurre-tourage-aop":
        # Pas d'indice de marché indépendant pour ce format professionnel (le
        # RNM ne cote que la plaquette 250g, un format différent, voir
        # FORMAT_DONNEES.md) : tendance plate, le niveau vient uniquement des
        # fournisseurs. Piste d'amélioration (pas faite, faute de temps) :
        # reprendre la forme de la tendance plaquette RNM comme approximation
        # du mouvement du marché (pas du niveau) — on n'a qu'un seul point
        # RNM plaquette pour l'instant, pas un historique à en tirer.
        return 1.0
    if product_id == "creme-liquide-35-standard":
        # Pic saisonnier de la demande (pâtisserie de fin d'année) : +3% en
        # novembre-décembre, hypothèse documentée, pas une mesure.
        mois_annee = MOIS[m][1]
        return 1.03 if mois_annee in (11, 12) else 1.0
    if product_id == "oeufs-cat-a-standard":
        # Pic saisonnier de Pâques : +4% en mars-avril, hypothèse documentée.
        mois_annee = MOIS[m][1]
        return 1.04 if mois_annee in (3, 4) else 1.0
    return 1.0


def bruit(fournisseur: str, product_id: str, m: int) -> float:
    """Écart déterministe de ±1.5%, reproductible (pas de hasard non documenté)."""
    cle = f"{fournisseur}-{product_id}-{m}".encode()
    valeur = int(hashlib.sha256(cle).hexdigest(), 16) % 1000 / 1000  # 0.0 -> 1.0
    return (valeur - 0.5) * 2 * 0.015  # -1.5% -> +1.5%


def main():
    lignes = []
    for product_id, fournisseurs in NIVEAUX_FOURNISSEURS.items():
        for fournisseur in FOURNISSEURS_RETENUS:
            origine, niveau_decembre = fournisseurs[fournisseur]
            for m in range(NB_MOIS):
                annee, mois = MOIS[m]
                prix = round(niveau_decembre * index_marche(product_id, m) * (1 + bruit(fournisseur, product_id, m)), 4)
                lignes.append({
                    "observation_id": f"sim-{fournisseur}-{product_id}-{annee}{mois:02d}",
                    "supplier_id": fournisseur,
                    "product_id": product_id,
                    "libelle_brut": f"Simulation {product_id} ({origine})",
                    "date_observation": date(annee, mois, 1).isoformat(),
                    "source_type": "simule",
                    "type_prix": "habituel",
                    "source_reference": "construire_prix_simules.py",
                    "conditionnement_libelle": "",
                    "quantite_conditionnement": "",
                    "unite_conditionnement": "",
                    "prix_conditionnement": "",
                    "ht_ou_ttc_source": "HT",
                    "taux_tva": TAUX_TVA,
                    "prix_unitaire_ht": prix,
                    "devise": "EUR",
                    "date_fin_validite": "",
                })

    entetes = list(lignes[0].keys())
    with open(FICHIER_SORTIE, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=entetes)
        writer.writeheader()
        writer.writerows(lignes)

    print(f"{len(lignes)} lignes écrites dans {FICHIER_SORTIE}")
    print(f"{len(NIVEAUX_FOURNISSEURS)} produits x {len(FOURNISSEURS_RETENUS)} fournisseurs x {NB_MOIS} mois")


if __name__ == "__main__":
    main()
