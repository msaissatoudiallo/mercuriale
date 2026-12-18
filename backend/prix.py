"""Les prix d'achat du boulanger, pour l'écran Mes prix (ticket #58).

Pour chaque produit : le dernier prix payé, sa variation depuis la facture
d'avant chez le même fournisseur, et un autre fournisseur moins cher s'il y en
a un. Repris du workflow n8n des CMO (nœud « App · Préparer les données »).

Choix : un fichier à part, sans toucher à la base dans le calcul
(prix_par_produit), pour pouvoir le tester avec de simples listes.
"""

from datetime import date, timedelta

from alertes import boulangerie_courante, lignes_avec_fournisseur
from base_donnees import BaseDonnees
from calculs import FENETRE_JOURS, arrondi_js, lire_date, meme_fournisseur, meme_produit, nombre
from marche import Marche


def est_utilisable(ligne: dict) -> bool:
    """Vrai si la ligne a un produit, une date et un prix au kilo (ou au litre, ou à la pièce)."""
    return bool(ligne.get("produit") and lire_date(ligne.get("date_document"))
                and (nombre(ligne.get("prix_par_unite_base")) or 0) > 0)


def devis_valables(lignes_devis: list[dict], aujourd_hui: date) -> list[dict]:
    """Les devis qu'on peut comparer aujourd'hui, hors promo.

    Un devis est valable jusqu'à sa date de fin de validité, si elle est écrite
    (un catalogue peut valoir 3 mois, remarque de Jane sur la PR #59). Sinon,
    30 jours après sa date, comme la règle des CMO. Une promo est temporaire :
    elle ne se compare pas à un prix habituel (#29).
    """
    valables = []
    for d in lignes_devis:
        if not est_utilisable(d) or d.get("type_prix") == "promo":
            continue
        fin_validite = (lire_date(d.get("date_fin_validite"))
                        or lire_date(d["date_document"]) + timedelta(days=FENETRE_JOURS))
        if fin_validite >= aujourd_hui:
            valables.append(d)
    return valables


def prix_par_produit(lignes_facture: list[dict], lignes_devis: list[dict], aujourd_hui: date,
                     marche: Marche | None = None) -> list[dict]:
    """Une fiche par produit acheté, dans la forme attendue par l'écran (#21).

    Paramètres :
        lignes_facture, lignes_devis : les lignes validées, avec le nom du fournisseur.
        aujourd_hui : la date du jour, à fixer dans les tests.
        marche : le marché INSEE (#64) ; sans lui, l'écran affiche « - ».
    Retourne les fiches, les plus fortes variations d'abord.
    """
    # Du plus récent au plus ancien : la première ligne d'un groupe est le dernier prix payé
    achats = sorted((l for l in lignes_facture if est_utilisable(l)),
                    key=lambda l: (lire_date(l["date_document"]), l.get("id") or 0), reverse=True)
    groupes: list[list[dict]] = []
    for ligne in achats:
        groupe = next((g for g in groupes if meme_produit(g[0], ligne)), None)
        if groupe is None:
            groupes.append([ligne])
        else:
            groupe.append(ligne)

    devis = devis_valables(lignes_devis, aujourd_hui)
    marche = marche or Marche({})
    fiches = []
    for groupe in groupes:
        dernier = groupe[0]
        prix = nombre(dernier["prix_par_unite_base"])
        # La facture d'avant, chez le même fournisseur : comparer deux
        # fournisseurs différents ne dirait pas si l'un d'eux a augmenté
        avant = next((l for l in groupe if meme_fournisseur(l, dernier)
                      and lire_date(l["date_document"]) < lire_date(dernier["date_document"])), None)
        ancien = nombre(avant["prix_par_unite_base"]) if avant else None

        ailleurs = min((d for d in devis if meme_produit(d, dernier) and not meme_fournisseur(d, dernier)),
                       key=lambda d: nombre(d["prix_par_unite_base"]), default=None)
        prix_ailleurs = arrondi_js(nombre(ailleurs["prix_par_unite_base"]), 2) if ailleurs else None
        fiches.append({
            "produit": dernier["produit"],
            "fournisseur": dernier.get("fournisseur") or "Fournisseur inconnu",
            "unite": dernier.get("unite_base"),
            "prix": arrondi_js(prix, 2),
            "date": lire_date(dernier["date_document"]).isoformat(),
            # None = premier achat chez ce fournisseur : l'écran affiche « 1er prix »
            "variation_pct": arrondi_js((prix - ancien) / ancien * 100, 1) if ancien else None,
            # Choix : on compare les prix arrondis, ceux que le boulanger voit
            "moins_cher": ({"fournisseur": ailleurs.get("fournisseur") or "Fournisseur inconnu", "prix": prix_ailleurs}
                           if ailleurs and prix_ailleurs < arrondi_js(prix, 2) else None),
            # Le marché INSEE (#64) : None si l'INSEE n'a pas répondu, l'écran affiche alors « - »
            "marche_france": marche.pour_produit(dernier["produit"]),
        })
    return sorted(fiches, key=lambda f: (-abs(f["variation_pct"] or 0), f["produit"]))


def donnees_prix(base: BaseDonnees, aujourd_hui: date | None = None, marche: Marche | None = None) -> dict:
    """Lit la base et prépare l'écran Mes prix. Cette fonction n'écrit rien.

    « marche » : la vue de tout le marché français (« Voir tout le marché »), None sans INSEE.
    """
    ici = boulangerie_courante(base)["id"]
    marche = marche or Marche({})
    fournisseurs = {f["id"]: f for f in base.lire("fournisseurs", boulangerie_id=f"eq.{ici}")}
    return {"prix": prix_par_produit(lignes_avec_fournisseur(base, "lignes_facture", ici, fournisseurs),
                                     lignes_avec_fournisseur(base, "lignes_devis", ici, fournisseurs),
                                     aujourd_hui or date.today(), marche),
            "marche": marche.vue_ensemble()}
