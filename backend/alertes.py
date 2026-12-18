"""Alertes et décisions du boulanger (ticket #31).

Trois étapes, reprises du workflow n8n des CMO (étapes 8, 9 et « App ») :
1. creer_alertes() : après la validation d'une facture, calcule les alertes,
   fait rédiger les textes et enregistre le tout (à appeler depuis le #19) ;
2. donnees_alertes() : prépare ce que l'écran Aujourd'hui affiche ;
3. enregistrer_decision() : note le choix du boulanger ; annuler_decision()
   et noter_message_envoye() complètent ce choix (#31, test du 18/12).

Rien n'est jamais envoyé au fournisseur ni commandé : une décision est une note.
"""

import logging
from datetime import date, datetime, timedelta, timezone

from agents.agent_redaction import AgentRedaction
from base_donnees import BaseDonnees, ErreurBase
from calculs import arrondi_js, calculer_alertes, meme_produit, nombre
from marche import Marche

journal = logging.getLogger(__name__)

CHOIX = ("Négocier", "Changer de fournisseur", "Garder")

# Les écrans utilisent les noms de la démo des CMO, la base des noms plus clairs (#22)
TYPE_ECRAN = {"hausse": "hausse", "moins_cher_ailleurs": "ailleurs",
              "hausse_et_moins_cher_ailleurs": "hausse_et_ailleurs"}

# Colonnes de la table alertes remplies directement par les calculs
COLONNES_CALCULS = (
    "type_alerte", "produit", "fournisseur", "fournisseur_id", "numero_document", "date_document", "unite_base",
    "ancien_prix", "date_ancien_prix", "nouveau_prix", "variation_pct", "quantite_30j", "impact_mensuel",
    "fournisseur_moins_cher", "prix_moins_cher", "date_prix_moins_cher", "ecart_pct", "economie_mensuelle",
)

# Champs envoyés aux écrans sans changement
CHAMPS_ECRAN = (
    "id", "produit", "fournisseur", "ancien_prix", "date_ancien_prix", "nouveau_prix", "variation_pct",
    "impact_mensuel", "quantite_30j", "fournisseur_moins_cher", "prix_moins_cher", "ecart_pct", "economie_mensuelle",
    "alerte", "doutes", "message_negociation", "sources", "numero_document", "date_document",
)

# Limites de lecture, comme chez les CMO
LIMITE_ALERTES = "200"
LIMITE_LIGNES = "1000"
DECISIONS_AFFICHEES = 8


class AlerteInconnue(Exception):
    """L'alerte demandée n'existe pas, ou appartient à une autre boulangerie."""


class DejaDecidee(Exception):
    """Une autre décision existe, et le boulanger n'a pas demandé à changer d'avis."""


class SansDecision(Exception):
    """Aucune décision « Négocier » sur cette alerte : pas de message à noter comme envoyé."""


def boulangerie_courante(base: BaseDonnees) -> dict:
    """La boulangerie de démonstration, seule utilisée tant qu'il n'y a pas de comptes."""
    trouvees = base.lire("boulangeries", demo="is.true", order="created_at", limit="1")
    if not trouvees:
        raise ErreurBase("Aucune boulangerie de démonstration dans la base.")
    return trouvees[0]


def lignes_avec_fournisseur(base: BaseDonnees, table: str, boulangerie_id: str, fournisseurs: dict) -> list[dict]:
    """Les lignes de facture ou de devis de la boulangerie, avec le nom de leur fournisseur.

    Les lignes n'ont que fournisseur_id ; les calculs et les écrans ont aussi
    besoin du nom. Sert aux alertes et à l'écran Mes prix (#58).

    Paramètres :
        table : « lignes_facture » ou « lignes_devis ».
        fournisseurs : {id: ligne de la table fournisseurs}.
    """
    lignes = base.lire(table, boulangerie_id=f"eq.{boulangerie_id}", order="date_document.desc", limit=LIMITE_LIGNES)
    return [{**ligne, "fournisseur": fournisseurs.get(ligne["fournisseur_id"], {}).get("nom")} for ligne in lignes]


# ---------- 1. Créer les alertes d'une facture validée ----------

def _calculer(base: BaseDonnees, boulangerie: dict, document: dict) -> tuple[list[dict], dict]:
    """Les alertes calculées pour ce document, et les contacts des fournisseurs.

    Ajout #19 (Melvyn) : sorti de creer_alertes(), sans rien changer au calcul,
    pour que rediger_alertes() refasse exactement le même calcul en arrière-plan.
    """
    fournisseurs = {f["id"]: f for f in base.lire("fournisseurs", boulangerie_id=f"eq.{boulangerie['id']}")}
    calculees = calculer_alertes(document,
                                 lignes_avec_fournisseur(base, "lignes_facture", boulangerie["id"], fournisseurs),
                                 lignes_avec_fournisseur(base, "lignes_devis", boulangerie["id"], fournisseurs))
    contacts = {identifiant: f.get("contact") for identifiant, f in fournisseurs.items()}
    return calculees, contacts


def creer_alertes(base: BaseDonnees, boulangerie: dict, document: dict, redacteur: AgentRedaction) -> list[dict]:
    """Calcule, rédige et enregistre les alertes d'une facture validée.

    À appeler par le #19, une fois les lignes de la facture enregistrées.

    Paramètres :
        boulangerie : la ligne de la table boulangeries (id, nom).
        document : id, fournisseur, fournisseur_id, numero_document,
            date_document et lignes (voir calculs.normaliser_document()).
        redacteur : AgentRedaction(client), ou AgentRedaction(None) sans IA.
    Retourne les alertes enregistrées (liste vide s'il n'y a rien à signaler).
    """
    # Choix : une facture ne crée ses alertes qu'une fois, même validée deux fois
    deja = base.lire("alertes", document_id=f"eq.{document['id']}")
    if deja:
        return deja

    calculees, contacts = _calculer(base, boulangerie, document)
    if not calculees:
        return []

    textes = redacteur.rediger(calculees, boulangerie["nom"], contacts)
    return base.ajouter("alertes", [
        {**{colonne: alerte.get(colonne) for colonne in COLONNES_CALCULS}, **texte,
         "boulangerie_id": boulangerie["id"], "document_id": document["id"]}
        for alerte, texte in zip(calculees, textes)
    ])


def rediger_alertes(base: BaseDonnees, boulangerie: dict, document: dict, redacteur: AgentRedaction) -> int:
    """Remplace les textes modèles des alertes d'un document par ceux de l'IA.

    Ajout #19 (Melvyn, demandé par Aïssatou) : à la validation, les alertes sont
    enregistrées tout de suite avec les textes modèles (AgentRedaction(None)),
    pour que le boulanger n'attende pas l'IA. Cette fonction tourne ensuite en
    arrière-plan : l'IA rédige, le code vérifie chaque chiffre (comme dans
    creer_alertes), et les textes acceptés remplacent les modèles.

    Choix : elle ne lève jamais d'erreur (personne n'attend sa réponse). Si
    l'IA ou la base ne répond pas, les textes modèles restent : l'alerte est
    déjà là, complète et juste.
    Retourne le nombre d'alertes mises à jour.
    """
    try:
        enregistrees = sorted(base.lire("alertes", document_id=f"eq.{document['id']}"), key=lambda a: a["id"])
        if not enregistrees or redacteur.client is None:
            return 0
        calculees, contacts = _calculer(base, boulangerie, document)
        textes = redacteur.rediger(calculees, boulangerie["nom"], contacts)
        mises_a_jour = 0
        for ligne, alerte, texte in zip(enregistrees, calculees, textes):
            # Sécurité : on ne met à jour que la même alerte (même produit), au cas
            # où une autre facture aurait été validée entre-temps
            if ligne.get("produit") != alerte.get("produit") or not texte["redaction_ia_conservee"]:
                continue
            base.modifier("alertes", {champ: texte[champ] for champ in
                                      ("alerte", "doutes", "message_negociation", "sources", "redaction_ia_conservee")},
                          id=f"eq.{ligne['id']}")
            mises_a_jour += 1
        return mises_a_jour
    except Exception as erreur:  # arrière-plan : on note, on ne plante pas
        journal.warning("Rédaction des alertes en arrière-plan impossible (%s).", type(erreur).__name__)
        return 0


# ---------- 2. Préparer l'écran ----------

def fiche_alerte(a: dict, fournisseurs: dict, marche: Marche) -> dict:
    """Une alerte de la base, dans la forme attendue par les écrans (#21), avec le marché INSEE (#64)."""
    hausse = (nombre(a.get("variation_pct")) or 0) > 0 and (nombre(a.get("ancien_prix")) or 0) > 0
    impact = (nombre(a.get("impact_mensuel")) or 0) if hausse else 0
    economie = nombre(a.get("economie_mensuelle")) or 0
    fournisseur = fournisseurs.get(a.get("fournisseur_id")) or {}
    marche_france = marche.pour_produit(a.get("produit") or "")
    return {
        **{champ: a.get(champ) for champ in CHAMPS_ECRAN},
        "type_alerte": TYPE_ECRAN.get(a.get("type_alerte"), a.get("type_alerte")),
        "unite": a.get("unite_base"),
        # Ce qu'on peut gagner : revenir à l'ancien prix OU passer chez le moins
        # cher. Le plus grand des deux, jamais la somme (sinon on compterait deux
        # fois le même produit).
        "a_gagner": max(0, impact, economie),
        # Pour préremplir l'envoi du message (brief n° 23)
        "coordonnees": {cle: fournisseur.get(cle) for cle in ("contact", "email", "telephone")},
        # Le marché INSEE (#64) : None si l'INSEE n'a pas répondu, les écrans cachent alors ce bloc
        "marche_france": marche_france,
        "marche_au_rythme": Marche.au_rythme(a, marche_france),
    }


def fiche_decision(d: dict, alerte: dict) -> dict:
    """Une décision, avec son alerte d'origine, dans la forme attendue par les écrans."""
    return {"decision_id": d["id"], "alerte_id": d["alerte_id"], "produit": d["produit"],
            "fournisseur": d["fournisseur"], "choix": d["choix"], "date": str(d["date"])[:10],
            # Pour que l'écran ne propose pas d'envoyer deux fois le même message (test du 18/12)
            "message_envoye_le": d.get("message_envoye_le"), "alerte": alerte}


def dernieres_par_produit(alertes: list[dict]) -> list[dict]:
    """Garde l'alerte la plus récente de chaque produit (règle des CMO)."""
    gardees = []
    for a in sorted(alertes, key=lambda x: (str(x["created_at"]), x["id"]), reverse=True):
        if not any(meme_produit(a, gardee) for gardee in gardees):
            gardees.append(a)
    return gardees


def donnees_alertes(base: BaseDonnees, maintenant: datetime | None = None, marche: Marche | None = None) -> dict:
    """Ce que l'écran Aujourd'hui affiche sur les alertes et les décisions.

    maintenant : l'heure actuelle, à fixer seulement dans les tests.
    marche : le marché INSEE (#64) ; sans lui, les écrans cachent le bloc du marché.
    """
    maintenant = maintenant or datetime.now(timezone.utc)
    marche = marche or Marche({})
    ici = f"eq.{boulangerie_courante(base)['id']}"
    alertes = base.lire("alertes", boulangerie_id=ici, order="created_at.desc", limit=LIMITE_ALERTES)
    fournisseurs = {f["id"]: f for f in base.lire("fournisseurs", boulangerie_id=ici)}
    # La table decisions n'a pas de colonne boulangerie : on passe par les alertes
    decisions = []
    if alertes:
        identifiants = ",".join(str(a["id"]) for a in alertes)
        decisions = base.lire("decisions", alerte_id=f"in.({identifiants})", order="date.desc,id.desc")

    decidees = {d["alerte_id"] for d in decisions}
    dernieres = dernieres_par_produit(alertes)
    a_decider = sorted((fiche_alerte(a, fournisseurs, marche) for a in dernieres if a["id"] not in decidees),
                       key=lambda a: a["a_gagner"], reverse=True)

    # Les hausses des 7 derniers jours, même décidées : une hausse reste une hausse
    debut = maintenant - timedelta(days=7)
    hausses = [a for a in dernieres if (nombre(a.get("impact_mensuel")) or 0) > 0
               and datetime.fromisoformat(a["created_at"]) >= debut]

    par_id = {a["id"]: a for a in alertes}
    return {
        "genere_le": maintenant.isoformat(),
        "semaine": {
            "hausse_mensuelle": arrondi_js(sum(nombre(a["impact_mensuel"]) for a in hausses)),
            "a_gagner": arrondi_js(sum(a["a_gagner"] for a in a_decider)),
            "produits": [a["produit"] for a in hausses],
        },
        "a_decider": a_decider,
        "decisions": [fiche_decision(d, fiche_alerte(par_id[d["alerte_id"]], fournisseurs, marche))
                      for d in decisions[:DECISIONS_AFFICHEES]],
    }


# ---------- 3. Enregistrer une décision ----------

def enregistrer_decision(base: BaseDonnees, alerte_id: int, choix: str, changer: bool = False) -> dict:
    """Note le choix du boulanger. Une seule décision par alerte.

    - première décision : elle est ajoutée ;
    - même choix envoyé deux fois (double clic) : rien ne change ;
    - autre choix : accepté seulement si « changer » est vrai (bouton
      « Changer d'avis », bug signalé par les CMO le 15/12).

    Retourne la ligne de la table decisions.
    Lève AlerteInconnue, DejaDecidee, ou ValueError si le choix est inconnu.
    """
    if choix not in CHOIX:
        raise ValueError(f"Choix inconnu : {choix}")
    alerte = alerte_de_la_boulangerie(base, alerte_id)

    cette_alerte = f"eq.{alerte_id}"
    existantes = base.lire("decisions", alerte_id=cette_alerte)
    if not existantes:
        try:
            return base.ajouter("decisions", {"alerte_id": alerte_id, "choix": choix, "produit": alerte["produit"],
                                              "fournisseur": alerte["fournisseur"]})[0]
        except ErreurBase as erreur:
            # Deux clics au même instant : la base n'en garde qu'un (index unique, #22)
            if not erreur.conflit:
                raise
            existantes = base.lire("decisions", alerte_id=cette_alerte)
            if not existantes:
                raise

    if existantes[0]["choix"] == choix:
        return existantes[0]
    if not changer:
        raise DejaDecidee()
    # Choix : un autre choix efface « message envoyé », qui ne concernait que « Négocier »
    return base.modifier("decisions", {"choix": choix, "date": date.today().isoformat(),
                                       "modifie_le": datetime.now(timezone.utc).isoformat(),
                                       "message_envoye_le": None},
                         alerte_id=cette_alerte)[0]


def alerte_de_la_boulangerie(base: BaseDonnees, alerte_id: int) -> dict:
    """L'alerte demandée, si elle appartient à la boulangerie courante. Lève AlerteInconnue sinon."""
    trouvees = base.lire("alertes", id=f"eq.{alerte_id}",
                         boulangerie_id=f"eq.{boulangerie_courante(base)['id']}")
    if not trouvees:
        raise AlerteInconnue()
    return trouvees[0]


def annuler_decision(base: BaseDonnees, alerte_id: int) -> None:
    """Annule la décision : l'alerte revient dans « À décider » (bouton « Annuler », test du 18/12).

    Choix : sans effet si aucune décision n'existe (double clic sur « Annuler »).
    """
    alerte_de_la_boulangerie(base, alerte_id)
    base.supprimer("decisions", alerte_id=f"eq.{alerte_id}")


def noter_message_envoye(base: BaseDonnees, alerte_id: int) -> dict:
    """Note que le boulanger a envoyé ou copié son message de négociation.

    Mercuriale n'envoie rien : c'est le boulanger qui envoie. On garde seulement
    la date, pour que l'écran affiche « Message copié ou envoyé le ... » au lieu de
    proposer de l'envoyer à nouveau (test du 18/12 avec Jane).
    Retourne la ligne de la table decisions. Lève AlerteInconnue ou SansDecision.
    """
    alerte_de_la_boulangerie(base, alerte_id)
    modifiees = base.modifier("decisions", {"message_envoye_le": datetime.now(timezone.utc).isoformat()},
                              alerte_id=f"eq.{alerte_id}", choix="eq.Négocier")
    if not modifiees:
        raise SansDecision()
    return modifiees[0]
