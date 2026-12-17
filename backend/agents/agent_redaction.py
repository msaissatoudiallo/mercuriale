"""Agent de rédaction des alertes (ticket #31).

Il reçoit les alertes déjà calculées par backend/calculs.py (#20) et demande à
l'IA d'écrire trois textes : la phrase de l'alerte, les doutes à vérifier et le
message de négociation. Repris des deux nœuds « 8 » du workflow n8n des CMO.

Règle des CMO : l'IA rédige, elle ne calcule jamais. Le code vérifie donc chaque
texte : s'il contient un prix, un pourcentage, un montant ou une date qui ne
vient pas des calculs, il est remplacé par un modèle écrit ici.

Choix : une panne de l'IA (quota dépassé, réponse illisible...) ne fait jamais
perdre une alerte. Les textes modèles prennent simplement le relais.

Choix : les « sources » (facture, dates, prix) sont toujours écrites par le
code. Ce sont des références exactes, l'IA n'y apporterait rien.
"""

import json
import logging
import re

from .agent import Agent, ClientIA, ErreurAgent

journal = logging.getLogger(__name__)

# Les textes demandés à l'IA
CHAMPS = ("alerte", "doutes", "message_negociation")

# Ce que l'IA reçoit de chaque alerte, en plus des chiffres mis en forme.
# Choix : rien de plus que le nécessaire, et jamais les coordonnées du
# fournisseur (nom du commercial, e-mail...). Ce sont des données
# personnelles : le code les ajoute ensuite (RGPD, #24).
CHAMPS_POUR_IA = ("type_alerte", "produit", "libelle_exact", "fournisseur", "fournisseur_moins_cher")

DOUTES_MODELE = ("Même qualité et même conditionnement ? (AOP ou standard, taux de matière grasse, format) "
                 "À vérifier avant de décider.")

# Un nombre à la française : 8,20 ou 1 240 ou 13.4
NOMBRE = r"\d+(?:\s\d{3})*(?:[.,]\d+)?"
# Chiffres « sensibles » : suivis de €, %, euros ou d'une unité. Les petits
# nombres ordinaires (« depuis 2 semaines ») ne sont pas contrôlés.
MONTANT = re.compile(rf"({NOMBRE})\s*(?:€|%|euros?\b|eur\b|/\s?(?:kg|l|litre|unité)\b)", re.I)
DECIMAL = re.compile(r"\d+[.,]\d+")
DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/\d{2,4})?\b")
# Un lien ou une adresse n'a rien à faire dans ces textes
LIEN = re.compile(r"https?:|www\.|\S+@\S+", re.I)
# Interdit dans le message quand le prix n'a pas augmenté
PARLE_DE_HAUSSE = re.compile(r"pass[ée]e?\s+[àa]\b|augment|hausse", re.I)


def _normal(texte: str) -> float:
    """« 8,20 » et « 8.2 » donnent le même nombre, pour pouvoir les comparer."""
    return float(re.sub(r"\s", "", texte).replace(",", "."))


def chiffres_sensibles(texte: str) -> tuple[set, set]:
    """Les prix, pourcentages et montants d'un texte, puis ses dates (jour, mois)."""
    nombres = {_normal(n) for n in MONTANT.findall(texte)} | {_normal(n) for n in DECIMAL.findall(texte)}
    dates = {(int(jour), int(mois)) for jour, mois in DATE.findall(texte)}
    return nombres, dates


def chiffres_autorises(alerte: dict) -> tuple[set, set]:
    """Les nombres et les dates qui viennent vraiment des calculs.

    Choix : on lit les « textes » mis en forme par calculs.py, plus le nom du
    produit (« Beurre 82 % » contient un pourcentage légitime).
    """
    nombres, dates = set(), set()
    for valeur in [*alerte["textes"].values(), alerte.get("produit"), alerte.get("libelle_exact")]:
        texte = str(valeur or "")
        # Deux lectures : « 1 240 » en un seul nombre, et « 82 » puis « 2 » séparés
        nombres |= {_normal(n) for n in re.findall(NOMBRE, texte)}
        nombres |= {_normal(n) for n in re.findall(r"\d+(?:[.,]\d+)?", texte)}
        dates |= chiffres_sensibles(texte)[1]
    return nombres, dates


def est_fiable(texte: str, alerte: dict) -> bool:
    """Vrai si tous les chiffres du texte viennent des calculs, et s'il n'a pas de lien."""
    nombres, dates = chiffres_sensibles(texte)
    nombres_ok, dates_ok = chiffres_autorises(alerte)
    return nombres <= nombres_ok and dates <= dates_ok and not LIEN.search(texte)


def textes_modeles(alerte: dict, nom_boulangerie: str) -> dict:
    """Les textes écrits par le code, sans IA. Repris des modèles des CMO."""
    t = alerte["textes"]
    hausse = bool(t.get("ancien_prix"))
    libelle = alerte.get("libelle_exact") or alerte["produit"]

    if hausse:
        morceaux = [f"{alerte['produit']} : {t['ancien_prix'].split('/')[0]} → {t['nouveau_prix']}, {t['variation']}"]
        if (alerte.get("impact_mensuel") or 0) > 0:
            morceaux.append(f"{t['impact_mensuel']} de plus par mois")
        corps = (f"Sur votre facture du {t['date_facture']}, le prix de « {libelle} » est passé à {t['nouveau_prix']} "
                 f"contre {t['ancien_prix']} le {t['date_ancien_prix']}. "
                 "Pouvons-nous en parler pour revenir à un tarif plus proche du précédent ?")
    else:
        morceaux = [f"{alerte['produit']} : {t['nouveau_prix']} chez {alerte['fournisseur']}"]
        corps = (f"Nous faisons le point sur nos achats de « {libelle} », facturé {t['nouveau_prix']} sur votre facture "
                 f"du {t['date_facture']}. Nous avons reçu des propositions autour de {t['prix_moins_cher']}. "
                 "Pourriez-vous nous faire une offre plus proche de ce tarif ?")
    if t.get("prix_moins_cher"):
        morceaux.append(f"{t['prix_moins_cher']} chez {alerte['fournisseur_moins_cher']} "
                        f"({t['ecart']} d'écart, {t['economie_mensuelle']} par mois à gagner)")
    return {
        "alerte": ", ".join(morceaux),
        "doutes": DOUTES_MODELE,
        "message_negociation": f"Bonjour,\n\n{corps}\n\nMerci d'avance,\nCordialement,\n{nom_boulangerie}",
    }


def ecrire_sources(alerte: dict) -> str:
    """D'où viennent les chiffres : la facture, le prix d'avant, le prix concurrent."""
    t = alerte["textes"]
    numero = f" n° {alerte['numero_document']}" if alerte.get("numero_document") else ""
    morceaux = [f"Facture {alerte['fournisseur']}{numero} du {t['date_facture']}"]
    if t.get("ancien_prix"):
        morceaux.append(f"prix précédent {t['ancien_prix']} le {t['date_ancien_prix']}")
    if t.get("prix_moins_cher"):
        morceaux.append(f"{alerte['fournisseur_moins_cher']} {t['prix_moins_cher']} le {t['date_prix_moins_cher']}")
    return " · ".join(morceaux)


def saluer(message: str, contact: str | None) -> str:
    """« Bonjour, » devient « Bonjour Paul Martin, » quand on connaît le commercial."""
    contact = (contact or "").strip()
    if not contact:
        return message
    return re.sub(r"^Bonjour\s*,", lambda _: f"Bonjour {contact},", message, count=1)


class AgentRedaction(Agent):
    """Rédige les textes des alertes ; le code garde le dernier mot sur les chiffres."""

    def __init__(self, client: ClientIA | None):
        """Branche l'agent sur une IA. Sans client (None), il n'utilise que les modèles."""
        super().__init__(client)
        self.systeme = self.lire_prompt("redaction_systeme.txt")
        self.modele_consigne = self.lire_prompt("redaction_alertes.txt")

    @staticmethod
    def verifier_reponse(donnees: dict) -> dict:
        """Contrôle la forme de la réponse : une liste d'objets sous « alertes »."""
        liste = donnees.get("alertes")
        if not isinstance(liste, list) or not all(isinstance(x, dict) for x in liste):
            raise ErreurAgent("Réponse illisible : la liste des alertes manque.")
        return donnees

    def demander_textes(self, alertes: list[dict], nom_boulangerie: str) -> dict:
        """Demande les textes à l'IA, pour toutes les alertes d'un coup (une seule demande).

        Retourne {numéro de l'alerte: textes}, vide si l'IA ne répond pas.
        """
        if self.client is None or not alertes:
            return {}
        donnees = [{"id": i, **{champ: a.get(champ) for champ in CHAMPS_POUR_IA},
                    "textes": {nom: texte for nom, texte in a["textes"].items() if texte}}
                   for i, a in enumerate(alertes, start=1)]
        consigne = self.remplir(self.modele_consigne, nom_boulangerie=nom_boulangerie,
                                alertes=json.dumps(donnees, ensure_ascii=False, indent=1))
        try:
            reponse = self.demander_json(self.systeme, consigne, verifier=self.verifier_reponse)
        except Exception as erreur:
            # Choix : toutes les erreurs, car chaque fournisseur d'IA a les siennes
            # (quota, réseau...). On note seulement leur type, pas le détail.
            journal.warning("Rédaction par l'IA impossible (%s) : textes modèles utilisés.", type(erreur).__name__)
            return {}
        return {str(x.get("id")): x for x in reponse["alertes"]}

    @staticmethod
    def est_acceptable(champ: str, texte: str, alerte: dict) -> bool:
        """Vrai si on peut garder ce texte de l'IA.

        Les chiffres doivent être justes. Pour le message au fournisseur, deux
        règles de plus : ne jamais nommer le concurrent, et ne pas parler de
        hausse quand il n'y en a pas.
        """
        if not est_fiable(texte, alerte):
            return False
        if champ != "message_negociation":
            return True
        concurrent = alerte.get("fournisseur_moins_cher")
        if concurrent and concurrent.lower() in texte.lower():
            return False
        return bool(alerte["textes"].get("ancien_prix")) or not PARLE_DE_HAUSSE.search(texte)

    def rediger(self, alertes: list[dict], nom_boulangerie: str, contacts: dict | None = None) -> list[dict]:
        """Rend les textes vérifiés de chaque alerte, dans le même ordre.

        Paramètres :
            alertes : le résultat de calculs.calculer_alertes().
            nom_boulangerie : pour signer le message.
            contacts : {fournisseur_id: nom du commercial} (facultatif).
        Retourne une liste de dictionnaires : alerte, sources, doutes,
            message_negociation, et redaction_ia_conservee (vrai si les trois
            textes de l'IA ont passé le contrôle).
        """
        reponses = self.demander_textes(alertes, nom_boulangerie)
        resultat = []
        for i, alerte in enumerate(alertes, start=1):
            textes = textes_modeles(alerte, nom_boulangerie)
            conserves = 0
            for champ in CHAMPS:
                propose = reponses.get(str(i), {}).get(champ)
                if isinstance(propose, str) and propose.strip() and self.est_acceptable(champ, propose, alerte):
                    textes[champ] = propose.strip()
                    conserves += 1
            message = textes["message_negociation"]
            if nom_boulangerie not in message:
                message = f"{message}\n{nom_boulangerie}"
            textes["message_negociation"] = saluer(message, (contacts or {}).get(alerte.get("fournisseur_id")))
            resultat.append({**textes, "sources": ecrire_sources(alerte),
                             "redaction_ia_conservee": conserves == len(CHAMPS)})
        return resultat
