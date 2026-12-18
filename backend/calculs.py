"""
Calculs des prix de Mercuriale (ticket #20).

Reprise en Python, à l'identique, de la logique du workflow n8n des CMO :
- nœud « 4 · Normalisation des prix » : prix au kilo / au litre, contrôles, doutes ;
- nœud « 7 · Calcul des variations » : hausse, impact mensuel, fournisseur moins cher ;
- nœud « 4 · Chercher un doublon » : même fournisseur et même numéro de document.

Règle des CMO : l'IA lit et rédige, elle ne calcule JAMAIS. Tous les chiffres
viennent de ce fichier.

Ce module ne parle ni à la base de données ni à l'IA : il reçoit des données
(dictionnaires Python) et renvoie des résultats. Il se teste donc tout seul
(voir backend/tests/test_calculs.py).
"""

import math
import re
import unicodedata
from datetime import date, timedelta

# ─────────────────────────────────────────────────────────────────────
# Réglages (les mêmes que dans le nœud « 0 · Réglages » des CMO)
# ─────────────────────────────────────────────────────────────────────

SEUIL_CONFIANCE = 0.8   # en dessous, la ligne lue par l'IA est « à vérifier »
SEUIL_PCT = 3           # hausse ou écart minimum, en %
SEUIL_EUROS_MOIS = 5    # impact minimum, en € par mois
SEUIL_FORT = 8          # au-delà de 8 %, on prévient même si le montant est petit
FENETRE_JOURS = 30      # période pour les quantités achetées et les devis comparés

# Conversion des contenances vers l'unité de base (kg ou L)
VERS_BASE = {"kg": 1, "g": 0.001, "mg": 0.000001, "l": 1, "cl": 0.01, "ml": 0.001}

SYMBOLE = {"kg": "kg", "L": "L", "unite": "unité"}


# ─────────────────────────────────────────────────────────────────────
# Petits outils
# ─────────────────────────────────────────────────────────────────────

def nombre(valeur):
    """Transforme « 16,40 », « 1 200 » ou 16.4 en nombre. Renvoie None si illisible."""
    if valeur is None or valeur == "":
        return None
    if isinstance(valeur, bool):
        return None
    if isinstance(valeur, (int, float)):
        return float(valeur) if math.isfinite(valeur) else None
    texte = re.sub(r"\s", "", str(valeur)).replace(",", ".", 1)
    try:
        n = float(texte)
    except ValueError:
        return None
    return n if math.isfinite(n) else None


def sans_accent(texte):
    """« Crème » devient « creme » : pour comparer des mots sans se soucier des accents."""
    decompose = unicodedata.normalize("NFD", str(texte or ""))
    return "".join(c for c in decompose if not unicodedata.combining(c)).strip().lower()


def arrondi_js(n, decimales=0):
    """Arrondi comme Math.round en JavaScript (0,5 arrondi vers le haut),
    pour obtenir exactement les mêmes chiffres que le workflow des CMO.
    (Le round() de Python arrondit 0,5 vers le nombre pair : 2,5 donnerait 2.)"""
    if n is None:
        return None
    facteur = 10 ** decimales
    return math.floor(n * facteur + 0.5) / facteur


def unite_base(unite):
    """L'unité de comparaison : « kg », « L » ou « unite »."""
    u = sans_accent(unite)
    if u in ("kg", "kilo", "kilogramme", "g"):
        return "kg"
    if u in ("l", "litre", "ml", "cl"):
        return "L"
    return "unite"


def euros(n, decimales=2):
    """16.4 → « 16,40 € »."""
    return f"{n:.{decimales}f}".replace(".", ",") + " €"


def pourcentage(n):
    """8.536 → « +8,5 % »."""
    signe = "+" if n > 0 else ""
    return signe + f"{arrondi_js(n, 1):g}".replace(".", ",") + " %"


def date_fr(iso):
    """« 2026-10-24 » → « 24/10/2026 »."""
    return "/".join(reversed(str(iso)[:10].split("-"))) if iso else ""


def lire_date(texte):
    """Une date « AAAA-MM-JJ » en objet date, ou None."""
    if isinstance(texte, date):
        return texte
    if texte and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(texte)[:10]):
        return date.fromisoformat(str(texte)[:10])
    return None


# ─────────────────────────────────────────────────────────────────────
# Nom du fournisseur harmonisé
# « GROSSISTE LEDUC » → « Grossiste Leduc », mais les sigles restent
# en majuscules (SAS, UHT…) et les petits mots en minuscules.
# ─────────────────────────────────────────────────────────────────────

SIGLES = {"SA", "SAS", "SASU", "SARL", "EURL", "SNC", "SCA", "GIE", "CHR", "PRO", "UHT",
          "AOP", "AOC", "IGP", "BIO", "MV", "FR", "UE", "CE", "II", "III"}
PETITS_MOTS = {"de", "du", "des", "la", "le", "les", "et", "en", "au", "aux", "sur", "sous", "a", "à"}


def nom_propre(texte):
    t = re.sub(r"\s+", " ", str(texte or "").strip())
    if not t or t != t.upper():
        return t  # déjà écrit normalement : on n'y touche pas
    mots = []
    for i, mot in enumerate(t.split(" ")):
        if mot in SIGLES:
            mots.append(mot)
            continue
        bas = mot.lower()
        if i > 0 and bas in PETITS_MOTS:
            mots.append(bas)
        elif i > 0 and re.match(r"^[dl][’']", bas):
            mots.append(bas[:2] + bas[2:3].upper() + bas[3:])
        else:
            mots.append(re.sub(r"(^|[-’'])([^\W\d_])", lambda m: m.group(1) + m.group(2).upper(), bas))
    return " ".join(mots)


# ─────────────────────────────────────────────────────────────────────
# 1. Normalisation d'un document lu par l'IA (nœud 4 des CMO)
# ─────────────────────────────────────────────────────────────────────

VRAC = re.compile(r"\b(bib|liq|liquide|bidon|seau|vrac|sac|\d+(?:[.,]\d+)?\s?(?:kg|g|l|cl|ml|litres?))\b", re.I)


def normaliser_ligne(ligne, type_document, facteur_remise=1.0):
    """Calcule le prix par unité de base d'une ligne et note ses doutes."""
    q = nombre(ligne.get("quantite"))
    pu = nombre(ligne.get("prix_unitaire_ht"))
    mt = nombre(ligne.get("montant_ht"))
    c = nombre(ligne.get("poids_ou_volume_unitaire"))
    n = nombre(ligne.get("nb_unites_par_colis"))
    n = 1 if n is None else n
    confiance = nombre(ligne.get("confiance")) or 0
    ub = unite_base(ligne.get("unite_base"))
    uc = sans_accent(ligne.get("unite_contenance"))
    motifs = []

    # Contenance d'une unité, convertie en kg ou en L.
    # L'IA met parfois « unité » sur un produit vendu au poids (sac, bidon, « 2KG »…).
    contenance = None
    vrac = VRAC.search(f"{ligne.get('libelle_exact') or ''} {ligne.get('produit') or ''}")
    if ub == "unite" and vrac and c is None:
        motifs.append("contenance manquante (produit vendu au poids ou au volume ?)")
    elif ub == "unite":
        contenance = 1
    elif c is None:
        motifs.append("contenance manquante")
    elif not uc:
        contenance = c
    elif uc in VERS_BASE:
        contenance = c * VERS_BASE[uc]
    else:
        motifs.append(f"unité « {ligne.get('unite_contenance')} » inconnue")

    # Contrôle : quantité × prix unitaire = montant (tolérance 0,5 %, au moins 2 centimes)
    if q is not None and pu is not None and mt is not None:
        if abs(q * pu - mt) > max(0.02, abs(mt) * 0.005):
            motifs.append("quantité × prix ≠ montant")
    elif type_document == "facture":
        motifs.append("chiffre illisible")
    if confiance < SEUIL_CONFIANCE:
        motifs.append("lecture incertaine")

    # Prix par unité de base = montant HT ÷ (quantité × contenance × unités par colis),
    # remise de pied de facture déduite
    prix_base = None
    if contenance and n > 0:
        if q and mt is not None:
            prix_base = mt / (q * contenance * n)
        elif pu is not None:
            prix_base = pu / (contenance * n)
    if prix_base is not None:
        prix_base *= facteur_remise
    quantite_base = q * contenance * n if (q is not None and contenance) else None
    if prix_base is None and not motifs:
        motifs.append("prix au kg/L incalculable")

    return {
        "libelle_exact": ligne.get("libelle_exact") or "",
        "produit": (ligne.get("produit") or ligne.get("libelle_exact") or "").strip(),
        "quantite": q,
        "prix_unitaire_ht": pu,
        "montant_ht": mt,
        "poids_ou_volume_unitaire": c,
        "unite_contenance": ligne.get("unite_contenance"),
        "nb_unites_par_colis": n,
        "unite_base": ub,
        "quantite_base": arrondi_js(quantite_base, 4),
        "prix_par_unite_base": arrondi_js(prix_base, 4),
        "confiance": confiance,
        "doute": bool(motifs),
        "motif_doute": ", ".join(motifs) or None,
    }


def normaliser_document(extraction, type_document, aujourd_hui=None, fournisseur_saisi=None):
    """Transforme ce que l'IA a lu (extraction JSON) en lignes prêtes à valider.

    extraction : le dictionnaire renvoyé par l'agent de lecture (#18), avec
        fournisseur, numero_document, date, lignes, qualite_image,
        remise_pied_pct, frais_hors_produits.
    type_document : « facture » ou « devis » (le bouton utilisé).
    Renvoie les lignes calculées, les avertissements et les informations à
    afficher au boulanger sur l'écran Valider.
    """
    aujourd_hui = aujourd_hui or date.today()
    fournisseur = nom_propre(fournisseur_saisi or extraction.get("fournisseur")) or "Fournisseur inconnu"
    numero = str(extraction["numero_document"]).strip() if extraction.get("numero_document") else None
    date_lue = lire_date(extraction.get("date"))
    date_doc = date_lue or aujourd_hui

    # Remise globale en bas de facture : comptée seulement si elle est plausible (0 à 50 %)
    remise = nombre(extraction.get("remise_pied_pct"))
    remise = remise if (remise is not None and 0 < remise < 50) else None
    facteur = 1 - remise / 100 if remise else 1.0

    lignes = [normaliser_ligne(l, type_document, facteur) for l in extraction.get("lignes") or []]

    avertissements, informations = [], []

    # Photo floue ou incomplète : toutes les lignes passent « à vérifier »
    qualite = sans_accent(extraction.get("qualite_image") or "nette")
    qualite_image = "partielle" if qualite.startswith("partiel") else "floue" if qualite.startswith("flou") else "nette"
    if qualite_image != "nette":
        avertissements.append(
            "Photo incomplète : une partie de la page manque. Vérifiez chaque ligne."
            if qualite_image == "partielle"
            else "Photo floue : vérifiez chaque chiffre, la date et le numéro avant de valider."
        )
        for l in lignes:
            l["doute"] = True
            l["motif_doute"] = ", ".join(filter(None, [l["motif_doute"], "photo floue"]))

    # Dates surprenantes
    if date_lue is None:
        avertissements.append(f"Date absente ou illisible : j'ai mis la date du jour ({date_fr(aujourd_hui.isoformat())}).")
    ecart_jours = (aujourd_hui - date_doc).days
    if ecart_jours > 120:
        avertissements.append(f"Date surprenante : {date_fr(date_doc.isoformat())}, il y a plus de 4 mois. Vérifiez la date imprimée.")
    if ecart_jours < -2:
        avertissements.append(f"Date dans le futur : {date_fr(date_doc.isoformat())}. Vérifiez la date imprimée.")
    annee_numero = re.search(r"20\d{2}", numero or "")
    if annee_numero and annee_numero.group(0) != str(date_doc.year):
        avertissements.append(f"Le numéro {numero} et la date {date_fr(date_doc.isoformat())} ne sont pas de la même année.")

    # Remise et frais : affichés au boulanger, jamais mélangés aux prix des produits
    if remise:
        remise_txt = f"{remise:g}".replace(".", ",")
        informations.append(f"Remise de {remise_txt} % en bas de facture : déduite des prix au kilo.")
    frais = []
    for f in extraction.get("frais_hors_produits") or []:
        montant = nombre((f or {}).get("montant_ht"))
        if montant:
            frais.append({"libelle": str((f or {}).get("libelle") or "").strip() or "Frais", "montant": montant})
    if frais:
        detail = ", ".join(f"{f['libelle']} {euros(f['montant'])}" for f in frais)
        informations.append(f"Frais hors produits (pas comptés dans les prix au kilo) : {detail}.")

    return {
        "type_document": type_document,
        "fournisseur": fournisseur,
        "numero_document": numero,
        "date_document": date_doc.isoformat(),
        "nb_lignes": len(lignes),
        "nb_doutes": sum(1 for l in lignes if l["doute"]),
        "qualite_image": qualite_image,
        "remise_pied_pct": remise,
        "frais_hors_produits": frais,
        "avertissements": avertissements,
        "informations": informations,
        "lignes": lignes,
    }


# ─────────────────────────────────────────────────────────────────────
# 2. Doublons (nœud « 4 · Chercher un doublon » des CMO)
# ─────────────────────────────────────────────────────────────────────

def meme_fournisseur(a, b):
    """Même fournisseur : par identifiant si on l'a, sinon par le nom (sans majuscules)."""
    if a.get("fournisseur_id") is not None and b.get("fournisseur_id") is not None:
        return a["fournisseur_id"] == b["fournisseur_id"]
    return sans_accent(a.get("fournisseur")) == sans_accent(b.get("fournisseur"))


def trouver_doublon(document, documents_existants):
    """Le document du même fournisseur avec le même numéro (validé ou en attente),
    ou None. Sans numéro, on ne peut pas savoir : pas de doublon.
    Rend le document trouvé, pour dire au boulanger lequel c'est (#67)."""
    if not document.get("numero_document"):
        return None
    return next((
        d for d in documents_existants
        if meme_fournisseur(document, d)
        and str(d.get("numero_document") or "").strip() == str(document["numero_document"]).strip()
        and d.get("statut", "validee") in ("validee", "en_attente")
    ), None)


def est_doublon(document, documents_existants):
    """Vrai si un document du même fournisseur avec le même numéro existe déjà."""
    return trouver_doublon(document, documents_existants) is not None


# ─────────────────────────────────────────────────────────────────────
# 3. Rapprochement des produits (même code que les CMO)
# Mots en commun + même unité + même famille : on ne compare jamais
# du beurre avec de la crème.
# ─────────────────────────────────────────────────────────────────────

MOTS_VIDES = {"de", "du", "des", "la", "le", "les", "en", "au", "a", "et", "x", "kg", "g", "l", "ml", "cl", "mg",
              "sac", "plaque", "plaq", "uht", "liquide", "liq", "entier", "entiers", "boite", "bidon", "carton", "bib"}
FAMILLES = {
    "viennoiserie": ["croissant", "croissants", "viennoiserie", "brioche", "chausson"],
    "chocolat": ["chocolat", "cacao", "couverture", "pralin", "praline", "gianduja", "pistoles"],
    "beurre": ["beurre"],
    "creme": ["creme", "chantilly"],
    "fromage": ["fromage", "emmental", "comte", "gruyere", "mozzarella", "chevre", "parmesan", "mascarpone"],
    "lait": ["lait"],
    "oeufs": ["oeuf", "oeufs", "ovoproduit", "jaunes", "blancs"],
    "farine": ["farine", "farines", "seigle", "epeautre", "sarrasin", "gruau"],
    "sucre": ["sucre", "cassonade", "vergeoise", "glucose", "fondant", "isomalt", "sirop"],
    "graisses": ["huile", "margarine", "graisse", "saindoux"],
    "levure": ["levure", "levain", "ameliorant"],
    "sel": ["sel"],
    "fruits_secs": ["amande", "amandes", "noisette", "noisettes", "noix", "pistache", "raisins"],
}


def mots_produit(nom):
    texte = sans_accent(nom).replace("œ", "oe").replace("æ", "ae")
    texte = re.sub(r"[^a-z0-9]+", " ", texte)
    return {m for m in texte.split(" ") if len(m) > 1 and m not in MOTS_VIDES}


def famille(mots):
    for nom, liste in FAMILLES.items():
        if any(m in mots for m in liste):
            return nom
    return None


def meme_produit(a, b):
    A, B = mots_produit(a.get("produit")), mots_produit(b.get("produit"))
    if not A or not B:
        return False
    if a.get("unite_base") and b.get("unite_base") and a["unite_base"] != b["unite_base"]:
        return False
    fa, fb = famille(A), famille(B)
    if fa and fb and fa != fb:
        return False
    communs = len(A & B)
    return communs / min(len(A), len(B)) >= 0.75 and communs / max(len(A), len(B)) >= 0.5


# ─────────────────────────────────────────────────────────────────────
# 4. Alertes (nœud « 7 · Calcul des variations » des CMO)
# ─────────────────────────────────────────────────────────────────────

def _prix_valide(ligne):
    return ligne.get("produit") and (nombre(ligne.get("prix_par_unite_base")) or 0) > 0


def _fenetre(date_doc):
    """La période de ±30 jours autour de la facture (FENETRE_JOURS)."""
    return date_doc - timedelta(days=FENETRE_JOURS), date_doc + timedelta(days=FENETRE_JOURS)


def _historique_du_fournisseur(lignes_facture, document, date_doc):
    """a. Les lignes du même fournisseur, avant la date de cette facture (requête 7a des CMO)."""
    return [l for l in lignes_facture if _prix_valide(l) and meme_fournisseur(l, document)
            and lire_date(l.get("date_document")) and lire_date(l["date_document"]) < date_doc]


def _devis_concurrents(lignes_devis, document, date_doc):
    """b. Les devis des autres fournisseurs, à ±30 jours, pas expirés et pas en promo (requête 7b)."""
    debut, fin = _fenetre(date_doc)
    concurrents = []
    for d in lignes_devis:
        jour = lire_date(d.get("date_document"))
        fin_validite = lire_date(d.get("date_fin_validite"))
        if (_prix_valide(d) and not meme_fournisseur(d, document) and jour and debut <= jour <= fin
                and (fin_validite is None or fin_validite >= date_doc) and d.get("type_prix") != "promo"):
            concurrents.append(d)
    return concurrents


def _achats_30_jours(lignes_facture, date_doc):
    """c. Les achats des 30 jours avant la facture, tous fournisseurs (requête 7c)."""
    debut, _ = _fenetre(date_doc)
    return [l for l in lignes_facture if l.get("produit") and lire_date(l.get("date_document"))
            and debut <= lire_date(l["date_document"]) <= date_doc]


def _mesurer(ligne, historique, concurrents, achats_30j):
    """Les chiffres d'une ligne : dernier prix, moins cher ailleurs, variation, impact, économie.

    Retourne None si la ligne n'a pas de prix au kilo ou au litre.
    Choix : max() et min() plutôt que trier toute la liste pour en garder un seul.
    """
    nouveau = nombre(ligne.get("prix_par_unite_base"))
    if nouveau is None:
        return None
    avant = max((h for h in historique if meme_produit(h, ligne)),
                key=lambda h: (str(h.get("date_document")), h.get("id") or 0), default=None)
    moins_cher = min((c for c in concurrents if meme_produit(c, ligne)),
                     key=lambda c: nombre(c["prix_par_unite_base"]), default=None)
    ancien = nombre(avant["prix_par_unite_base"]) if avant else None
    prix_ailleurs = nombre(moins_cher["prix_par_unite_base"]) if moins_cher else None
    qte30 = sum(nombre(a.get("quantite_base")) or 0 for a in achats_30j if meme_produit(a, ligne))

    variation = (nouveau - ancien) / ancien * 100 if ancien else None
    impact = (nouveau - ancien) * qte30 if ancien is not None else None
    ecart = (nouveau - prix_ailleurs) / prix_ailleurs * 100 if prix_ailleurs else None
    gain = (nouveau - prix_ailleurs) * qte30 if prix_ailleurs is not None else None
    return {
        "nouveau": nouveau, "avant": avant, "ancien": ancien, "moins_cher": moins_cher,
        "prix_ailleurs": prix_ailleurs, "qte30": qte30, "variation": variation, "impact": impact,
        "ecart": ecart, "gain": gain,
        "hausse": _depasse_les_seuils(variation, impact),
        "ailleurs": _depasse_les_seuils(ecart, gain),
    }


def _depasse_les_seuils(pct, euros_mois):
    """Plus de 3 % ET (au moins 5 €/mois OU au moins 8 %) : la règle des alertes."""
    return pct is not None and pct > SEUIL_PCT and (euros_mois >= SEUIL_EUROS_MOIS or pct >= SEUIL_FORT)


def _fiche_alerte(document, ligne, date_doc, m):
    """L'alerte d'une ligne, avec ses chiffres et ses textes déjà mis en forme."""
    hausse, ailleurs = m["hausse"], m["ailleurs"]
    ancien, avant, moins_cher = m["ancien"], m["avant"], m["moins_cher"]
    u = SYMBOLE.get(ligne.get("unite_base"), ligne.get("unite_base"))
    type_alerte = ("hausse_et_moins_cher_ailleurs" if hausse and ailleurs
                   else "hausse" if hausse else "moins_cher_ailleurs")
    return {
        "type_alerte": type_alerte,
        "produit": ligne.get("produit"),
        "libelle_exact": ligne.get("libelle_exact"),
        "fournisseur": document.get("fournisseur"),
        "fournisseur_id": document.get("fournisseur_id"),
        "numero_document": document.get("numero_document"),
        "date_document": date_doc.isoformat(),
        "unite_base": ligne.get("unite_base"),
        "ancien_prix": arrondi_js(ancien, 2) if ancien is not None else None,
        "date_ancien_prix": str(avant["date_document"])[:10] if avant else None,
        "nouveau_prix": arrondi_js(m["nouveau"], 2),
        "variation_pct": arrondi_js(m["variation"], 1) if m["variation"] is not None else None,
        "quantite_30j": arrondi_js(m["qte30"], 2),
        "impact_mensuel": arrondi_js(m["impact"]) if m["impact"] is not None else None,
        "fournisseur_moins_cher": moins_cher.get("fournisseur") if ailleurs else None,
        "prix_moins_cher": arrondi_js(m["prix_ailleurs"], 2) if ailleurs else None,
        "date_prix_moins_cher": str(moins_cher["date_document"])[:10] if ailleurs else None,
        "ecart_pct": arrondi_js(m["ecart"], 1) if ailleurs else None,
        "economie_mensuelle": arrondi_js(m["gain"]) if ailleurs else None,
        # Chiffres déjà mis en forme : l'agent de rédaction (#31) doit les recopier tels quels,
        # et le code vérifiera qu'il ne les a pas changés.
        "textes": {
            "ancien_prix": f"{euros(ancien)}/{u}" if hausse else None,
            "nouveau_prix": f"{euros(m['nouveau'])}/{u}",
            "variation": pourcentage(m["variation"]) if hausse else None,
            "impact_mensuel": euros(arrondi_js(m["impact"]), 0) if hausse else None,
            "quantite_mois": f"{arrondi_js(m['qte30'], 1):g}".replace(".", ",") + f" {u}",
            "date_facture": date_fr(date_doc.isoformat()),
            "date_ancien_prix": date_fr(avant["date_document"]) if hausse else None,
            "prix_moins_cher": f"{euros(m['prix_ailleurs'])}/{u}" if ailleurs else None,
            "date_prix_moins_cher": date_fr(moins_cher["date_document"]) if ailleurs else None,
            "ecart": pourcentage(m["ecart"]) if ailleurs else None,
            "economie_mensuelle": euros(arrondi_js(m["gain"]), 0) if ailleurs else None,
        },
    }


def calculer_alertes(document, lignes_facture, lignes_devis):
    """Compare chaque ligne d'une facture validée à l'historique et aux devis.

    document : la facture validée (fournisseur, fournisseur_id, numero_document,
        date_document, lignes), déjà enregistrée.
    lignes_facture : toutes les lignes de facture de la boulangerie (y compris celles
        de ce document, comme dans le workflow des CMO).
    lignes_devis : toutes les lignes de devis de la boulangerie.

    Une alerte est créée si :
    - hausse : le prix monte de plus de 3 % par rapport au dernier prix payé chez ce
      fournisseur ET (coûte au moins 5 €/mois OU la hausse atteint 8 %) ;
    - moins cher ailleurs : un devis d'un autre fournisseur (±30 jours, encore valable)
      est plus de 3 % moins cher, avec la même condition 5 €/mois ou 8 %.
      Les prix promo sont exclus : une promo temporaire ne se compare pas à un prix
      habituel (règle du schéma docs/BASE_DE_DONNEES.md et du format data, #29).

    Choix (relecture avec la grille de Hakim, #75) : chaque étape est une petite
    fonction nommée ; les résultats sont les mêmes, les tests le vérifient.
    """
    date_doc = lire_date(document["date_document"])
    historique = _historique_du_fournisseur(lignes_facture, document, date_doc)
    concurrents = _devis_concurrents(lignes_devis, document, date_doc)
    achats_30j = _achats_30_jours(lignes_facture, date_doc)

    alertes = []
    for ligne in document["lignes"]:
        mesure = _mesurer(ligne, historique, concurrents, achats_30j)
        if mesure and (mesure["hausse"] or mesure["ailleurs"]):
            alertes.append(_fiche_alerte(document, ligne, date_doc, mesure))
    return alertes
