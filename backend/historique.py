"""L'historique des documents validés : onglets Factures et Devis (ticket #67).

Retour du test d'Audrey (18/12) : l'Historique ne montrait que les décisions,
on ne retrouvait pas les factures chargées. Les photos ne sont pas gardées
après validation (choix de confidentialité, voir creer_la_base.sql) : on
montre donc ce qui a été enregistré, ligne par ligne (produits, quantités, prix).

Choix : les 100 derniers documents, du plus récent au plus ancien (environ
3 mois pour une boulangerie avec 4 fournisseurs, dont un moulin chaque semaine).
Les prix plus anciens restent dans la base : les calculs s'en servent toujours.
"""

from alertes import boulangerie_courante
from base_donnees import BaseDonnees
from calculs import arrondi_js, nombre

LIMITE_DOCUMENTS = 100
TABLES = {"facture": "lignes_facture", "devis": "lignes_devis"}
# Ce que l'écran montre de chaque ligne enregistrée
CHAMPS_LIGNE = ("produit", "libelle_exact", "quantite", "prix_unitaire_ht", "montant_ht", "unite_base",
                "prix_par_unite_base", "doute", "motif_doute")


def fiche_historique(document: dict, lignes: list[dict], fournisseurs: dict) -> dict:
    """Un document validé, avec ses lignes, dans la forme attendue par l'écran Historique."""
    lignes = sorted(lignes, key=lambda l: l.get("id") or 0)
    montants = [nombre(l.get("montant_ht")) for l in lignes]
    total = sum(m for m in montants if m) if any(montants) else None
    fournisseur = fournisseurs.get(document.get("fournisseur_id")) or {}
    return {
        "id": document["id"],
        "type_document": document["type_document"],
        "fournisseur": fournisseur.get("nom") or document.get("fournisseur_lu") or "Fournisseur inconnu",
        "numero_document": document.get("numero_document") or next(
            (l.get("numero_document") for l in lignes if l.get("numero_document")), None),
        "date_document": str(document.get("date_document") or "")[:10] or None,
        "valide_le": str(document.get("traite_le") or "")[:10] or None,
        "total_ht": arrondi_js(total, 2) if total is not None else None,
        "lignes": [{champ: l.get(champ) for champ in CHAMPS_LIGNE} for l in lignes],
    }


def donnees_historique(base: BaseDonnees) -> dict:
    """Les factures et les devis validés de la boulangerie, avec leurs lignes. N'écrit rien."""
    ici = f"eq.{boulangerie_courante(base)['id']}"
    documents = base.lire("documents", boulangerie_id=ici, statut="eq.validee",
                          order="date_document.desc,id.desc", limit=str(LIMITE_DOCUMENTS))
    fournisseurs = {f["id"]: f for f in base.lire("fournisseurs", boulangerie_id=ici)}
    # Une lecture par table (pas une par document) : 2 appels à la base au plus
    lignes_par_document: dict[int, list[dict]] = {}
    for type_document, table in TABLES.items():
        ids = [str(d["id"]) for d in documents if d["type_document"] == type_document]
        if ids:
            for ligne in base.lire(table, document_id=f"in.({','.join(ids)})"):
                lignes_par_document.setdefault(ligne["document_id"], []).append(ligne)
    fiches = [fiche_historique(d, lignes_par_document.get(d["id"], []), fournisseurs) for d in documents]
    return {"factures": [f for f in fiches if f["type_document"] == "facture"],
            "devis": [f for f in fiches if f["type_document"] == "devis"]}
