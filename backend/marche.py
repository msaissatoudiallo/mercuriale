"""Le marché français : les prix de l'INSEE face aux prix du boulanger (ticket #64).

Repris du workflow n8n des CMO (nœud « App · Préparer les données ») : pour
chaque produit, l'indice de prix INSEE le plus proche (beurre, farine...),
son évolution sur 1, 3, 6 mois et 1 an, et la matière première qui le fait
bouger quelques mois plus tard (le blé pour la farine, le lait pour le beurre).

Les données : séries INSEE publiques et gratuites, sans clé (« Banque de
données macroéconomiques », format SDMX). Elles changent une fois par mois :
le serveur les garde en mémoire une journée, pour ne pas appeler l'INSEE à
chaque ouverture des écrans. Si l'INSEE ne répond pas, l'application marche
quand même : les écrans cachent le bloc du marché, et l'INSEE n'est redemandée
que 5 minutes plus tard (sinon chaque écran attendrait la fin du délai).

Choix (KISS) : on ne reprend pas les cours mondiaux en dollars des CMO (cacao,
sucre), qui demandent aussi le taux de change de la BCE.
"""

import logging
import re
import time
from datetime import date

import httpx2 as httpx

from calculs import arrondi_js, mots_produit, nombre

journal = logging.getLogger(__name__)

ADRESSE_INSEE = "https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/"
DELAI_SECONDES = 10
# Une journée : l'INSEE publie une fois par mois, inutile de redemander plus souvent
DUREE_CACHE_SECONDES = 24 * 3600
# INSEE en panne : on attend 5 minutes avant de redemander (remarque de Jane sur la PR #66)
DUREE_CACHE_PANNE_SECONDES = 5 * 60
# 13 mois suffisent pour l'évolution sur un an
NB_MOIS = 13

SOURCES = {
    "production": "INSEE, prix de production de l'industrie française pour le marché français",
    "agricole": "INSEE, prix agricoles à la production",
    "magasin": "INSEE, prix moyen de vente au détail en France",
}
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre")

# Les familles de produits, avec leur série INSEE (identifiant « idbank »), repris des CMO.
# mots : un produit appartient à la famille si l'un de ces mots (ou groupe de mots) est dans son nom.
# approximatif : l'indice INSEE est plus large que la famille (« conserves de fruits » pour les fruits
# secs, « autres produits alimentaires » pour la levure et le sel) ; l'écran le signale.
CATALOGUE = (
    {"cle": "viennoiserie", "id": "010763732", "libelle": "Viennoiseries et pâtisseries", "de": "des viennoiseries",
     "type": "production", "mots": ("croissant", "croissants", "viennoiserie", "viennoiseries", "brioche",
                                    "brioches", "pain chocolat", "pain raisins", "chausson")},
    {"cle": "chocolat", "id": "010763741", "libelle": "Chocolat et cacao", "de": "du chocolat", "type": "production",
     "mots": ("chocolat", "cacao", "couverture", "pralin", "praline", "gianduja", "pepites", "pistoles", "nougatine",
              "confiserie")},
    {"cle": "beurre", "id": "010763694", "libelle": "Beurre", "de": "du beurre", "type": "production",
     "mots": ("beurre",), "amont": "lait_vache"},
    {"cle": "creme", "id": "010763691", "libelle": "Crème", "de": "de la crème", "type": "production",
     "mots": ("creme", "chantilly"), "amont": "lait_vache"},
    {"cle": "fromage", "id": "010763692", "libelle": "Fromages", "de": "des fromages", "type": "production",
     "mots": ("fromage", "emmental", "comte", "gruyere", "mozzarella", "chevre", "parmesan", "raclette", "camembert",
              "brie", "reblochon", "mascarpone")},
    {"cle": "lait", "id": "010763690", "libelle": "Lait", "de": "du lait", "type": "production", "mots": ("lait",),
     "amont": "lait_vache"},
    {"cle": "oeufs", "id": "010776696", "libelle": "Œufs", "de": "des œufs", "type": "agricole",
     "mots": ("oeuf", "oeufs", "ovoproduit", "ovoproduits", "jaunes", "blancs")},
    {"cle": "farine", "id": "010763720", "libelle": "Farines", "de": "des farines", "type": "production",
     "mots": ("farine", "farines", "t45", "t55", "t65", "t80", "t110", "t150", "seigle", "epeautre", "sarrasin",
              "gruau"), "amont": "ble"},
    {"cle": "sucre", "id": "010763740", "libelle": "Sucre", "de": "du sucre", "type": "production",
     "mots": ("sucre", "cassonade", "vergeoise", "glucose", "fondant", "isomalt", "sirop")},
    {"cle": "graisses", "id": "010763686", "libelle": "Huiles et matières grasses", "de": "des matières grasses",
     "type": "production", "mots": ("huile", "margarine", "graisse", "saindoux", "olive", "colza")},
    {"cle": "confiture", "id": "010763681", "libelle": "Confitures et nappages", "de": "des confitures",
     "type": "production", "mots": ("confiture", "gelee", "marmelade", "nappage", "marrons")},
    {"cle": "puree", "id": "010763682", "libelle": "Purées et compotes de fruits", "de": "des purées de fruits",
     "type": "production", "mots": ("puree", "compote", "coulis", "fourrage")},
    {"cle": "fruits_secs", "id": "010763679", "libelle": "Fruits secs et fruits préparés", "de": "des fruits secs",
     "type": "production", "approximatif": True,
     "mots": ("amande", "amandes", "noisette", "noisettes", "noix", "pistache", "pistaches",
                                    "raisins", "confits", "coco", "pecan", "cajou")},
    {"cle": "pommes", "id": "000641367", "libelle": "Pommes", "de": "des pommes", "type": "magasin",
     "mots": ("pomme", "pommes")},
    {"cle": "poires", "id": "000641369", "libelle": "Poires", "de": "des poires", "type": "magasin",
     "mots": ("poire", "poires")},
    {"cle": "citrons", "id": "000641434", "libelle": "Citrons", "de": "des citrons", "type": "magasin",
     "mots": ("citron", "citrons")},
    {"cle": "fruits", "id": "010776699", "libelle": "Fruits frais", "de": "des fruits frais", "type": "agricole",
     "mots": ("fraise", "fraises", "framboise", "framboises", "abricot", "abricots", "myrtille", "myrtilles",
              "cerise", "cerises", "peche", "peches", "fruits", "fruit", "rhubarbe", "mangue")},
    {"cle": "ingredients", "id": "010763751", "libelle": "Levure, sel, arômes, graines", "de": "de ces ingrédients",
     "type": "production", "approximatif": True,
     "mots": ("levure", "ameliorant", "sel", "vanille", "arome", "epice", "epices", "cannelle",
                                    "gelatine", "pectine", "agar", "colorant", "bicarbonate", "levain", "graines",
                                    "sesame", "pavot", "lin")},
    {"cle": "amidon", "id": "010763728", "libelle": "Amidon et fécules", "de": "de l'amidon", "type": "production",
     "mots": ("amidon", "fecule", "maizena")},
    {"cle": "emballages", "id": "010763805", "libelle": "Emballages papier et carton", "de": "des emballages",
     "type": "production", "mots": ("sachet", "sachets", "boite", "boites", "carton", "cartons", "papier",
                                    "emballage", "emballages", "etiquette", "etiquettes", "serviette", "serviettes",
                                    "pochette", "caissette", "caissettes", "ruban")},
)
# Sans famille reconnue : l'ensemble des produits alimentaires, signalé comme approximatif
ENSEMBLE = {"cle": "ensemble", "id": "010763627", "libelle": "Produits alimentaires (ensemble)",
            "de": "des produits alimentaires", "type": "production", "mots": (), "approximatif": True}
# La matière première qui fait bouger le prix quelques mois plus tard
AMONT = {
    "ble": {"id": "010776600", "libelle": "Blé tendre", "type": "agricole"},
    "lait_vache": {"id": "010776693", "libelle": "Lait de vache", "type": "agricole"},
}


def mois_avant(periode: str, n: int) -> str:
    """Le mois n mois avant « AAAA-MM » : mois_avant("2026-02", 3) donne « 2025-11 »."""
    annee, mois = map(int, periode.split("-"))
    total = annee * 12 + (mois - 1) - n
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def tendance(evolution: float | None) -> str | None:
    """« hausse » à partir de +1 %, « baisse » à partir de -1 %, « stable » entre les deux."""
    if evolution is None:
        return None
    return "hausse" if evolution >= 1 else "baisse" if evolution <= -1 else "stable"


class Serie:
    """Une série INSEE : une valeur par mois, et ses évolutions depuis le dernier mois connu."""

    def __init__(self, valeurs: dict[str, float]):
        """valeurs : {« AAAA-MM »: valeur}, au moins une."""
        self.valeurs = valeurs
        self.periode = max(valeurs)
        self.valeur = valeurs[self.periode]

    @property
    def mois(self) -> str:
        """Le dernier mois connu, en toutes lettres : « novembre 2026 »."""
        annee, mois = self.periode.split("-")
        return f"{MOIS[int(mois) - 1]} {annee}"

    def evolution(self, nb_mois: int) -> float | None:
        """L'évolution en % sur nb_mois, depuis le dernier mois connu (None si le mois d'avant manque)."""
        avant = self.valeurs.get(mois_avant(self.periode, nb_mois))
        return arrondi_js((self.valeur / avant - 1) * 100, 1) if avant else None


class Marche:
    """Les séries INSEE chargées, et ce que les écrans en affichent."""

    def __init__(self, series: dict[str, Serie]):
        """series : {idbank: Serie}. Vide si l'INSEE n'a pas répondu."""
        self.series = series

    @staticmethod
    def lire_xml(xml: str) -> dict[str, Serie]:
        """Lit la réponse SDMX de l'INSEE. Une valeur manquante (« NaN ») est ignorée."""
        series = {}
        for attributs, corps in re.findall(r"<Series ([^>]*)>(.*?)</Series>", xml, re.S):
            idbank = re.search(r'IDBANK="(\d+)"', attributs)
            valeurs = {periode: float(valeur) for periode, valeur
                       in re.findall(r'TIME_PERIOD="([^"]+)" OBS_VALUE="([^"]+)"', corps) if valeur != "NaN"}
            if idbank and valeurs:
                series[idbank.group(1)] = Serie(valeurs)
        return series

    @classmethod
    def depuis_xml(cls, xml: str) -> "Marche":
        """Le marché à partir d'une réponse de l'INSEE (sert aussi aux tests, sans internet)."""
        return cls(cls.lire_xml(xml))

    @staticmethod
    def famille(produit: str) -> dict | None:
        """La famille du produit dans le catalogue, ou None si aucun mot ne correspond."""
        mots = mots_produit(produit)
        return next((c for c in CATALOGUE
                     if any(set(groupe.split(" ")) <= mots for groupe in c["mots"])), None)

    def fiche(self, famille: dict) -> dict | None:
        """Le bloc « Marché français » d'une famille, dans la forme des écrans (#21). None sans données."""
        serie = self.series.get(famille["id"])
        if serie is None:
            return None
        amont = AMONT.get(famille.get("amont"))
        serie_amont = self.series.get(amont["id"]) if amont else None
        return {
            "indice": famille["libelle"],
            "de": famille["de"],
            "mois": serie.mois,
            "evolution_1_mois": serie.evolution(1),
            "evolution_3_mois": serie.evolution(3),
            "evolution_6_mois": serie.evolution(6),
            "evolution_1_an": serie.evolution(12),
            "tendance": tendance(serie.evolution(3)),
            "source": SOURCES[famille["type"]],
            "approximatif": famille.get("approximatif", False),
            # Seuls les prix en magasin sont de vrais prix au kilo ; les autres sont des indices
            "prix_kg": arrondi_js(serie.valeur, 2) if famille["type"] == "magasin" else None,
            "amont": {"indice": amont["libelle"], "mois": serie_amont.mois,
                      "evolution_3_mois": serie_amont.evolution(3), "evolution_6_mois": serie_amont.evolution(6),
                      "evolution_1_an": serie_amont.evolution(12), "source": SOURCES[amont["type"]]}
            if serie_amont else None,
            "cours": None,
        }

    def pour_produit(self, produit: str) -> dict | None:
        """Le marché d'un produit : sa famille, sinon l'ensemble de l'alimentaire (approximatif)."""
        return self.fiche(self.famille(produit) or ENSEMBLE)

    @staticmethod
    def au_rythme(alerte: dict, marche: dict | None) -> dict | None:
        """Le prix « au rythme du marché » : l'ancien prix, augmenté comme l'indice sur une durée comparable.

        Repris de auRythmeDuMarche() des CMO. La durée est l'écart entre les deux
        factures, arrondi au mois (de 1 à 12) ; l'INSEE publie avec un à deux mois
        de retard (le mois suivant pour l'industrie, environ deux mois pour
        l'agriculture), on compare donc aux derniers mois connus.
        """
        ancien = nombre(alerte.get("ancien_prix"))
        if not marche or not ancien or not alerte.get("date_ancien_prix") or not alerte.get("date_document"):
            return None
        jours = (date.fromisoformat(str(alerte["date_document"])[:10])
                 - date.fromisoformat(str(alerte["date_ancien_prix"])[:10])).days
        nb_mois = min(12, max(1, round(jours / 30)))
        cle = "evolution_1_an" if nb_mois == 12 else f"evolution_{nb_mois}_mois"
        evolution = marche.get(cle)
        if evolution is None:  # 2, 4, 5... mois : pas de série exacte, on prend la plus proche
            proche = 1 if nb_mois <= 1 else 3 if nb_mois <= 3 else 6 if nb_mois <= 6 else 12
            evolution = marche.get("evolution_1_an" if proche == 12 else f"evolution_{proche}_mois")
        if evolution is None:
            return None
        prix = arrondi_js(ancien * (1 + evolution / 100), 2)
        return {"mois_compares": nb_mois, "evolution_marche": evolution, "prix_kg": prix,
                "ecart_kg": arrondi_js(nombre(alerte["nouveau_prix"]) - prix, 2),
                "ecart_points": arrondi_js(nombre(alerte["variation_pct"]) - evolution, 1)}

    def vue_ensemble(self) -> dict | None:
        """« Voir tout le marché français » de l'écran Mes prix : une ligne par famille."""
        lignes = []
        for famille in CATALOGUE:
            fiche = self.fiche(famille)
            if fiche:
                lignes.append({"cle": famille["cle"], "libelle": famille["libelle"], "type": famille["type"],
                               "mois": fiche["mois"], "evolution_3_mois": fiche["evolution_3_mois"],
                               "evolution_1_an": fiche["evolution_1_an"], "tendance": fiche["tendance"],
                               "prix_kg": fiche["prix_kg"],
                               "prix_libelle": "prix moyen en magasin" if fiche["prix_kg"] else None})
        if not lignes:
            return None
        return {"lignes": lignes, "reperes": [], "sources": "INSEE (indices et prix moyens, mise à jour mensuelle)"}


def identifiants() -> list[str]:
    """Toutes les séries à demander à l'INSEE, en une seule fois."""
    return [c["id"] for c in CATALOGUE] + [ENSEMBLE["id"]] + [a["id"] for a in AMONT.values()]


def telecharger(transport: httpx.BaseTransport | None = None) -> Marche:
    """Demande les séries à l'INSEE. Rend un marché vide si l'INSEE ne répond pas (jamais d'erreur).

    transport : remplacé dans les tests, pour répondre sans internet.
    """
    try:
        with httpx.Client(timeout=DELAI_SECONDES, transport=transport) as client:
            reponse = client.get(ADRESSE_INSEE + "+".join(identifiants()), params={"lastNObservations": NB_MOIS})
            reponse.raise_for_status()
        return Marche.depuis_xml(reponse.text)
    except httpx.HTTPError as erreur:
        journal.warning("INSEE injoignable (%s) : bloc du marché caché.", type(erreur).__name__)
        return Marche({})


_cache: tuple[float, Marche] | None = None


def obtenir_marche() -> Marche:
    """Le marché, gardé en mémoire une journée ; s'il est vide (INSEE en panne), 5 minutes seulement."""
    global _cache
    if _cache is None or time.monotonic() - _cache[0] > duree_cache(_cache[1]):
        _cache = (time.monotonic(), telecharger())
    return _cache[1]


def duree_cache(marche: Marche) -> int:
    """Combien de secondes garder ce marché : une journée, ou 5 minutes s'il est vide."""
    return DUREE_CACHE_SECONDES if marche.series else DUREE_CACHE_PANNE_SECONDES
