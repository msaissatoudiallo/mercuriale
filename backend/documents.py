"""Import des documents : un tunnel facture et un tunnel devis (ticket #19).

Le parcours d'un document, repris du workflow n8n des CMO (étapes 1 à 7) :
1. enregistrer_envoi() : le boulanger envoie une photo ou un PDF avec le bouton
   « Facture » ou « Devis ». Le document est noté « en_attente », sans lignes :
   la lecture n'a pas encore eu lieu. Le serveur répond tout de suite.
2. lire_document() : en arrière-plan, l'agent de lecture (#18) lit le
   document. On range ce que l'IA a lu, on cherche un doublon, et on note si
   le document est bien du type annoncé.
3. fiche_document() : ce que l'écran affiche (lecture en cours, à valider,
   type à confirmer, doublon ou erreur).
4. changer_type() : le boulanger confirme l'autre type, SANS relire le
   document (décision prise avec les CMO le 16/12).
5. valider_document() : le boulanger valide (avec ses corrections) ou refuse.
   C'est seulement là que les prix sont enregistrés et que les alertes sont
   créées (#31). Règle des CMO : rien n'entre dans les prix sans lui.

Pourquoi la lecture en arrière-plan : le 17/12, une lecture par Gemini
gratuit a pris de 77 à 335 secondes, et l'API était parfois saturée (erreurs
503). Le boulanger ne doit pas attendre devant l'écran.

Choix : le fichier n'est gardé qu'en mémoire, le temps de la lecture. Il
n'est jamais écrit sur le disque ni dans la base (moins de données
personnelles à protéger, RGPD #24). Le stockage Supabase pourra être ajouté
si on veut revoir la photo plus tard.
"""

import logging
import time
from datetime import date, datetime, timedelta, timezone

from agents.agent import Agent, ErreurAgent
from agents.agent_lecture import TAILLE_MAX, TYPES_ANNONCES, TYPES_MIME_ACCEPTES, AgentLecture
from agents.agent_redaction import AgentRedaction
from alertes import boulangerie_courante, creer_alertes
from base_donnees import BaseDonnees, ErreurBase
from calculs import date_fr, meme_fournisseur, normaliser_document, sans_accent, trouver_doublon

journal = logging.getLogger(__name__)

# Attentes avant de relancer une lecture refusée par une API saturée (503) ou
# limitée (429 par minute). Choix : 30 s puis 2 min, car Google précise que les
# pics de demande sont « usually temporary », et une limite par minute est
# levée en moins d'une minute (mesure du 18/12 : de nouveau disponible 2 min après).
RELANCES_SECONDES = (30, 120)
CODES_SATURATION = (500, 503)

# Ni une facture ni un devis (photo d'autre chose) : décision du call CMO du 16/12,
# on refuse au lieu de demander « Facture ou devis ? » (bug trouvé en test le 18/12 :
# l'écran affichait « Plutôt undefined ? » et un document vide pouvait être validé)
MESSAGE_PAS_UN_DOCUMENT = "Ce document n'est ni une facture ni un devis : envoyez une facture ou un devis."
# Lecture interrompue (serveur redémarré pendant la lecture, demandé par Aïssatou)
MESSAGE_INTERROMPUE = "La lecture a été interrompue. Renvoyez le document."
# Nos relances durent au plus 8 à 9 minutes : au-delà de 10, la lecture est perdue
LECTURE_MAX = timedelta(minutes=10)

# Corrections possibles d'une contenance (écran Valider, outils/corrections.js)
UNITES_CORRECTION = {"g": "kg", "kg": "kg", "mL": "L", "cL": "L", "L": "L"}


class DocumentInconnu(Exception):
    """Le document demandé n'existe pas, ou appartient à une autre boulangerie."""


class DejaTraite(Exception):
    """Le document a déjà été validé ou refusé : on ne le traite pas deux fois."""


class PlusAncienEnAttente(Exception):
    """Un document plus ancien du même fournisseur attend : il faut le valider d'abord (règle des CMO)."""

    def __init__(self, ancien: dict):
        self.ancien = ancien
        numero = f" n° {ancien['numero_document']}" if ancien.get("numero_document") else ""
        super().__init__(f"Validez d'abord le document{numero} du {date_fr(str(ancien['date_document']))} "
                         "de ce fournisseur : sinon la hausse entre les deux ne serait pas vue.")


class DocumentVide(Exception):
    """Aucune ligne lue sur le document : il n'y a aucun prix à enregistrer."""


class FichierRefuse(Exception):
    """Fichier vide, trop lourd ou d'un format non lu. Message lisible par le boulanger."""


def maintenant() -> str:
    """L'heure actuelle en UTC, au format attendu par la base (timestamptz)."""
    return datetime.now(timezone.utc).isoformat()


# ---------- 1. L'envoi ----------

def verifier_fichier(contenu: bytes) -> str:
    """Vérifie le fichier AVANT de créer le document, et rend son type MIME.

    Pourquoi ici et pas seulement dans l'agent : le boulanger doit savoir tout
    de suite que sa photo est refusée, pas après la lecture en arrière-plan.
    Les règles sont celles de l'agent de lecture (#18), on ne les recopie pas.
    """
    if not contenu:
        raise FichierRefuse("Le fichier est vide.")
    if len(contenu) > TAILLE_MAX:
        raise FichierRefuse("Le fichier est trop lourd (10 Mo au maximum).")
    type_mime = Agent.type_mime(contenu)
    if type_mime not in TYPES_MIME_ACCEPTES:
        raise FichierRefuse("Format non lu : envoyez une photo (JPEG, PNG, WebP) ou un PDF.")
    return type_mime


def enregistrer_envoi(base: BaseDonnees, type_annonce: str, nom_fichier: str | None,
                      fournisseur_saisi: str | None) -> dict:
    """Crée le document « en_attente », sans lignes (la lecture va suivre).

    Retourne la ligne créée dans la table documents (avec son id).
    """
    if type_annonce not in TYPES_ANNONCES:
        raise ValueError(f"Type inconnu : {type_annonce}")
    boulangerie = boulangerie_courante(base)
    return base.ajouter("documents", {
        "boulangerie_id": boulangerie["id"],
        "type_document": type_annonce,
        "statut": "en_attente",
        "nom_fichier": (nom_fichier or "document")[:200],
        # Choix : le fournisseur tapé par le boulanger est gardé à part, il
        # passe avant celui lu par l'IA (même règle que calculs.py).
        "fournisseur_lu": (fournisseur_saisi or "").strip() or None,
        # lignes_lues vide = « lecture en cours » pour les écrans
        "lignes_lues": None,
        "demo": bool(boulangerie.get("demo")),
    })[0]


# ---------- 2. La lecture, en arrière-plan ----------

def est_saturation(erreur: Exception) -> bool:
    """Vrai si l'IA a refusé parce qu'elle est saturée (503), et pas à cause de nous."""
    code = getattr(erreur, "code", None) or getattr(erreur, "status_code", None)
    return code in CODES_SATURATION or "UNAVAILABLE" in str(erreur)


def est_limite_passagere(erreur: Exception) -> bool:
    """Vrai si l'IA a refusé à cause d'une limite de débit qui va se lever (429 par minute).

    Ajout (mesure du 18/12) : avec gemini-3.5-flash-lite, qui lit en 2 s, 15
    lectures en 30 s ont déclenché des 429, levés 2 minutes plus tard. Un envoi
    groupé peut donc les rencontrer : on relance, comme pour une saturation.
    Choix : la doc de Google ne dit pas comment distinguer une limite par
    minute d'une limite par jour. On relance donc tout 429, sauf si le message
    parle d'une limite par jour (« PerDay ») : celle-ci ne se lève qu'à minuit,
    heure du Pacifique (doc « Rate limits »), relancer ne servirait à rien.
    """
    code = getattr(erreur, "code", None) or getattr(erreur, "status_code", None)
    return code == 429 and "PerDay" not in str(erreur)


def lire_avec_relances(agent: AgentLecture, contenu: bytes, type_annonce: str, fournisseur_saisi: str | None,
                       produits_connus: list[str], attentes=RELANCES_SECONDES) -> dict:
    """Lit le document, et relance plus tard si l'IA est saturée.

    attentes : les pauses entre deux essais (mises à 0 dans les tests).
    Lève la dernière erreur si tous les essais échouent.
    """
    for attente in (*attentes, None):
        try:
            return agent.lire(contenu, type_annonce, fournisseur_saisi, produits_connus)
        except Exception as erreur:  # chaque fournisseur d'IA a ses propres erreurs
            if attente is None or not (est_saturation(erreur) or est_limite_passagere(erreur)):
                raise
            journal.warning("IA saturée ou limitée, nouvel essai dans %s s.", attente)
            time.sleep(attente)
    raise AssertionError("inaccessible")  # la boucle rend ou lève toujours


def produits_deja_connus(base: BaseDonnees, boulangerie_id: str) -> list[str]:
    """Les noms de produits déjà validés, pour que l'IA réutilise les mêmes (#18)."""
    noms = []
    for table in ("lignes_facture", "lignes_devis"):
        for ligne in base.lire(table, boulangerie_id=f"eq.{boulangerie_id}", order="date_document.desc", limit="300"):
            if ligne.get("produit") and ligne["produit"] not in noms:
                noms.append(ligne["produit"])
    return noms


def lire_document(base: BaseDonnees, document_id: int, contenu: bytes, agent: AgentLecture,
                  attentes=RELANCES_SECONDES) -> None:
    """Lit le document et range le résultat. Appelée en arrière-plan.

    Choix : cette fonction ne lève jamais d'erreur. Personne n'attend sa
    réponse : une erreur est donc écrite dans le document, pour que l'écran
    puisse dire au boulanger quoi faire.
    """
    try:
        document = base.lire("documents", id=f"eq.{document_id}")[0]
        fournisseur_saisi = document.get("fournisseur_lu")
        connus = produits_deja_connus(base, document["boulangerie_id"])
        lu = lire_avec_relances(agent, contenu, document["type_document"], fournisseur_saisi, connus, attentes)
    except Exception as erreur:
        journal.error("Lecture du document %s impossible (%s).", document_id, type(erreur).__name__)
        message = (str(erreur) if isinstance(erreur, ErreurAgent)
                   else "L'IA de lecture est indisponible pour le moment. Renvoyez le document un peu plus tard.")
        try:
            base.modifier("documents", {"lignes_lues": {"erreur": message}}, id=f"eq.{document_id}")
        except ErreurBase:
            pass  # base injoignable aussi : rien de plus à faire, c'est noté dans le journal
        return

    if lu["type_lu"] == "autre":
        # Choix : on range une erreur, comme une lecture ratée. L'écran sait déjà
        # l'afficher (Scanner, envoi groupé, « Infos » d'Aujourd'hui), sans changement.
        base.modifier("documents", {"lignes_lues": {"erreur": MESSAGE_PAS_UN_DOCUMENT, "type_lu": "autre"},
                                    "modele_ia": lu["modele"]}, id=f"eq.{document_id}")
        return

    normalise = normaliser_document(lu["extraction"], document["type_document"], fournisseur_saisi=fournisseur_saisi)
    valeurs = {
        # Choix : on garde la lecture BRUTE de l'IA. Changer de type ou appliquer
        # les corrections du boulanger refait les calculs, sans relire le document.
        "lignes_lues": {"extraction": lu["extraction"], "type_lu": lu["type_lu"], "bon_type": lu["bon_type"],
                        "fournisseur_saisi": fournisseur_saisi},
        "fournisseur_lu": normalise["fournisseur"],
        "numero_document": normalise["numero_document"],
        "date_document": normalise["date_document"],
        "nb_lignes": normalise["nb_lignes"],
        "nb_doutes": normalise["nb_doutes"],
        "qualite_image": normalise["qualite_image"],
        "informations": " ".join(normalise["avertissements"] + normalise["informations"]) or None,
        "modele_ia": lu["modele"],
    }

    # Doublon (nœud « 4 · Chercher un doublon » des CMO) : même fournisseur,
    # même numéro, déjà validé ou en attente. Le document est alors refusé.
    autres = [{"fournisseur": d.get("fournisseur_lu"), "numero_document": d.get("numero_document"),
               "statut": d.get("statut"), "created_at": d.get("created_at"), "traite_le": d.get("traite_le")}
              for d in base.lire("documents", boulangerie_id=f"eq.{document['boulangerie_id']}")
              if d["id"] != document_id and d.get("lignes_lues")]
    deja = trouver_doublon({"fournisseur": normalise["fournisseur"], "numero_document": normalise["numero_document"]},
                           autres)
    if deja:
        valeurs["statut"] = "refusee"
        valeurs["traite_le"] = maintenant()
        valeurs["informations"] = message_doublon(normalise, deja, document["type_document"])
        valeurs["lignes_lues"]["doublon"] = True
    base.modifier("documents", valeurs, id=f"eq.{document_id}")


# ---------- 3. Ce que l'écran affiche ----------

def message_doublon(normalise: dict, deja: dict, type_document: str) -> str:
    """Dit quel document existait déjà, et où le retrouver (retour du test d'Audrey, #67)."""
    debut = f"Le document n° {normalise['numero_document']} de {normalise['fournisseur']} "
    if deja.get("statut") == "en_attente":
        return debut + "a déjà été envoyé : il attend dans « À valider ». Il n'est pas compté deux fois."
    quand = f" le {date_fr(str(deja['traite_le']))}" if deja.get("traite_le") else ""
    onglet = "Factures" if type_document == "facture" else "Devis"
    return debut + f"a déjà été validé{quand} : retrouvez-le dans Historique, onglet {onglet}. Il n'est pas compté deux fois."


def marquer_lectures_interrompues(base: BaseDonnees) -> int:
    """Au démarrage du serveur : les lectures en cours ont été perdues.

    Pourquoi : la lecture tourne dans le serveur, en arrière-plan. Si le
    serveur redémarre (nouveau déploiement sur Render, plantage), elle
    disparaît, et le document resterait « lecture » pour toujours. On le passe
    donc en erreur, pour que le boulanger sache tout de suite qu'il doit le
    renvoyer. Si une lecture se termine malgré tout (ancien serveur encore en
    marche pendant un déploiement), lire_document() réécrit le document : son
    résultat remplace l'erreur.

    Choix : toutes les boulangeries, et filtre en Python (lignes_lues vide)
    plutôt qu'en base : la table est petite, et le code reste simple.
    Retourne le nombre de documents passés en erreur.
    """
    en_cours = [d for d in base.lire("documents", statut="eq.en_attente") if not d.get("lignes_lues")]
    for d in en_cours:
        base.modifier("documents", {"lignes_lues": {"erreur": MESSAGE_INTERROMPUE}}, id=f"eq.{d['id']}")
    return len(en_cours)


def lecture_trop_longue(d: dict, heure: datetime | None = None) -> bool:
    """Vrai si le document est « en lecture » depuis plus de 10 minutes (filet de secours).

    heure : l'heure actuelle, à fixer seulement dans les tests.
    """
    try:
        cree_le = datetime.fromisoformat(str(d.get("created_at")))
    except ValueError:
        return False  # date illisible : on ne conclut rien
    if cree_le.tzinfo is None:
        cree_le = cree_le.replace(tzinfo=timezone.utc)
    return (heure or datetime.now(timezone.utc)) - cree_le > LECTURE_MAX


def document_de_la_boulangerie(base: BaseDonnees, document_id: int) -> dict:
    """Le document demandé, s'il appartient bien à la boulangerie courante."""
    boulangerie = boulangerie_courante(base)
    trouves = base.lire("documents", id=f"eq.{document_id}", boulangerie_id=f"eq.{boulangerie['id']}")
    if not trouves:
        raise DocumentInconnu()
    return trouves[0]


def fiche_document(d: dict, heure: datetime | None = None) -> dict:
    """Un document dans la forme attendue par les écrans Scanner et Valider (#21).

    « etat » dit à l'écran quoi montrer :
    - lecture : l'IA lit encore (l'écran repose la question un peu plus tard) ;
    - erreur : la lecture a échoué, avec un message ;
    - doublon : déjà enregistré, rien à faire ;
    - type_a_confirmer : l'IA a lu un autre type que le bouton choisi ;
    - a_valider : les lignes sont prêtes à être vérifiées ;
    - validee ou refusee : déjà traité.
    """
    fiche = {"id": d["id"], "type_document": d["type_document"], "statut": d["statut"],
             "nom_fichier": d.get("nom_fichier"), "source": "app"}
    lu = d.get("lignes_lues")
    if not lu:
        # Filet de secours si le démarrage n'a pas pu marquer le document
        if d["statut"] == "en_attente" and lecture_trop_longue(d, heure):
            return {**fiche, "etat": "erreur", "message": MESSAGE_INTERROMPUE}
        return {**fiche, "etat": "lecture"}
    if "erreur" in lu:
        return {**fiche, "etat": "erreur", "message": lu["erreur"]}

    normalise = normaliser_document(avec_date_corrigee(lu), d["type_document"],
                                    fournisseur_saisi=lu.get("fournisseur_saisi"))
    fiche.update({
        "fournisseur": normalise["fournisseur"],
        "numero_document": normalise["numero_document"],
        "date_document": d.get("date_document") or normalise["date_document"],
        "qualite_image": normalise["qualite_image"],
        "nb_lignes": normalise["nb_lignes"],
        "nb_doutes": normalise["nb_doutes"],
        "avertissement": " ".join(normalise["avertissements"]) or None,
        "informations": " ".join(normalise["informations"]) or None,
        "lignes": normalise["lignes"],
        "type_lu": lu.get("type_lu"),
        "modele_ia": d.get("modele_ia"),
    })
    if d["statut"] != "en_attente":
        etat = "doublon" if lu.get("doublon") else d["statut"]
        return {**fiche, "etat": etat, "message": d.get("informations") if lu.get("doublon") else None}
    # Le boulanger a déjà confirmé le type : on ne lui repose pas la question
    if not lu.get("bon_type", True) and not lu.get("type_confirme"):
        return {**fiche, "etat": "type_a_confirmer"}
    return {**fiche, "etat": "a_valider"}


# Où vont les lignes validées, et les colonnes enregistrées pour chaque type
TABLES_LIGNES = {"facture": "lignes_facture", "devis": "lignes_devis"}
COLONNES_LIGNES = {
    "facture": ("libelle_exact", "produit", "quantite", "prix_unitaire_ht", "montant_ht", "poids_ou_volume_unitaire",
                "unite_contenance", "nb_unites_par_colis", "unite_base", "quantite_base", "prix_par_unite_base",
                "confiance", "doute", "motif_doute"),
    "devis": ("libelle_exact", "produit", "unite_base", "prix_par_unite_base", "confiance", "doute", "motif_doute"),
}

# Les documents lus, prêts à valider (avec ou sans question sur le type)
ETATS_LUS = ("a_valider", "type_a_confirmer")
# Plus de 4 mois d'écart : la date du plus ancien est sans doute mal lue (même seuil que
# « Date surprenante » dans calculs.py). Il ne bloque pas : sa date sera corrigée à la validation.
ECART_MAX = timedelta(days=120)


def plus_ancien_en_attente(fiche: dict, fiches: list[dict]) -> dict | None:
    """Le document plus ancien à valider d'abord, ou None (règle « attendre » des CMO, #19).

    Même fournisseur, même type, date plus ancienne, lu et pas encore validé :
    sinon la hausse entre les deux factures ne serait pas vue (le prix
    « d'avant » arriverait après). Le plus ancien de tous, pour valider dans l'ordre.
    Choix : un document daté de plus de 4 mois avant ne bloque pas (date sans
    doute mal lue, cas de la photo floue lue « 2024 » au test du 18/12).
    """
    if fiche.get("etat") not in ETATS_LUS:
        return None
    jour = date.fromisoformat(str(fiche["date_document"])[:10])
    anciens = [x for x in fiches if x["id"] != fiche["id"] and x.get("etat") in ETATS_LUS
               and x["type_document"] == fiche["type_document"] and meme_fournisseur(x, fiche)
               and jour - ECART_MAX <= date.fromisoformat(str(x["date_document"])[:10]) < jour]
    ancien = min(anciens, key=lambda x: (str(x["date_document"]), x["id"]), default=None)
    return ({"id": ancien["id"], "numero_document": ancien.get("numero_document"),
             "date_document": ancien["date_document"]} if ancien else None)


def fiches_en_attente(base: BaseDonnees, boulangerie_id: str) -> list[dict]:
    """Les documents en attente d'une boulangerie, chacun avec « attendre » (None ou le plus ancien)."""
    attente = base.lire("documents", boulangerie_id=f"eq.{boulangerie_id}", statut="eq.en_attente",
                        order="created_at.desc", limit="50")
    fiches = [fiche_document(d) for d in attente]
    return [{**f, "attendre": plus_ancien_en_attente(f, fiches)} for f in fiches]


def documents_a_traiter(base: BaseDonnees) -> list[dict]:
    """Les documents en attente de la boulangerie : en lecture, à valider ou en erreur."""
    return fiches_en_attente(base, boulangerie_courante(base)["id"])


# ---------- 4. Confirmer l'autre type ----------

def changer_type(base: BaseDonnees, document_id: int, nouveau_type: str) -> dict:
    """Le boulanger confirme que c'est une facture (ou un devis), sans relecture.

    Choix : la lecture brute est gardée, seuls les calculs changent (un devis
    n'a pas de quantité livrée). Aucun nouvel appel à l'IA, donc aucun quota.
    """
    if nouveau_type not in TYPES_ANNONCES:
        raise ValueError(f"Type inconnu : {nouveau_type}")
    d = document_de_la_boulangerie(base, document_id)
    if d["statut"] != "en_attente":
        raise DejaTraite()
    lu = d.get("lignes_lues") or {}
    if "extraction" not in lu:
        raise DejaTraite()  # encore en lecture, ou lecture en erreur : rien à confirmer
    lu = {**lu, "type_confirme": True}
    normalise = normaliser_document(lu["extraction"], nouveau_type, fournisseur_saisi=lu.get("fournisseur_saisi"))
    modifie = base.modifier("documents", {"type_document": nouveau_type, "lignes_lues": lu,
                                          "nb_doutes": normalise["nb_doutes"]}, id=f"eq.{document_id}")
    return fiche_document(modifie[0])


def avec_date_corrigee(lu: dict) -> dict:
    """La lecture de l'IA, avec la date corrigée par le boulanger s'il l'a changée."""
    if lu.get("date_corrigee"):
        return {**lu["extraction"], "date": lu["date_corrigee"]}
    return lu["extraction"]


def corriger_date(base: BaseDonnees, document_id: int, nouvelle_date: date) -> dict:
    """Le boulanger corrige la date avant de valider : elle est enregistrée tout de suite.

    Remarque de Jane (PR #68) : la règle « attendre » comparait les dates lues
    par l'IA. Une date mal lue pouvait bloquer une autre facture à tort, ou
    faire valider dans le désordre. Avec la date corrigée enregistrée, l'ordre
    est recalculé aussitôt. Sans relecture : aucun appel à l'IA.
    """
    d = document_de_la_boulangerie(base, document_id)
    lu = d.get("lignes_lues") or {}
    if d["statut"] != "en_attente" or "extraction" not in lu:
        raise DejaTraite()
    iso = nouvelle_date.isoformat()
    modifie = base.modifier("documents", {"date_document": iso, "lignes_lues": {**lu, "date_corrigee": iso}},
                            id=f"eq.{document_id}")
    return fiche_document(modifie[0])


# ---------- 5. Valider ou refuser ----------

def appliquer_corrections(extraction: dict, corrections: list[dict] | None) -> tuple[list[dict], list[int]]:
    """Applique les corrections du boulanger aux lignes lues par l'IA.

    Format envoyé par l'écran Valider (outils/corrections.js) :
    [{"i": 0, "ignorer": true}] ou [{"i": 1, "contenance": 25, "unite": "kg", "montant_ht": 186}].

    Retourne (lignes brutes corrigées, numéros des lignes ignorées).
    Choix : on corrige la lecture BRUTE, puis calculs.py refait le prix au kilo.
    Le serveur ne fait jamais confiance à un prix calculé par le navigateur.
    """
    lignes = [dict(l) for l in extraction.get("lignes") or []]
    ignorees = []
    for c in corrections or []:
        i = c.get("i")
        if not isinstance(i, int) or not 0 <= i < len(lignes):
            continue  # numéro de ligne inconnu : on l'ignore plutôt que de planter
        if c.get("ignorer"):
            ignorees.append(i)
            continue
        ligne = lignes[i]
        if c.get("unite") == "piece":
            ligne.update({"unite_base": "unite", "poids_ou_volume_unitaire": 1, "unite_contenance": None})
        elif c.get("unite") in UNITES_CORRECTION and (c.get("contenance") or 0) > 0:
            ligne.update({"poids_ou_volume_unitaire": c["contenance"], "unite_contenance": c["unite"],
                          "unite_base": UNITES_CORRECTION[c["unite"]]})
        if isinstance(c.get("montant_ht"), (int, float)) and c["montant_ht"] > 0:
            ligne["montant_ht"] = c["montant_ht"]
        ligne["corrigee"] = True
    return lignes, ignorees


def trouver_ou_creer_fournisseur(base: BaseDonnees, boulangerie_id: str, nom: str) -> dict:
    """Le fournisseur de ce nom (ou d'un de ses autres noms), créé s'il est nouveau.

    Choix : comparaison sans majuscules ni accents, comme calculs.meme_fournisseur,
    pour que « GROSSISTE LEDUC » et « Grossiste Leduc » soient le même.
    """
    cle = sans_accent(nom)
    for f in base.lire("fournisseurs", boulangerie_id=f"eq.{boulangerie_id}"):
        if cle in [sans_accent(n) for n in [f["nom"], *(f.get("autres_noms") or [])]]:
            return f
    return base.ajouter("fournisseurs", {"boulangerie_id": boulangerie_id, "nom": nom})[0]


def valider_document(base: BaseDonnees, document_id: int, reponse: str,
                     corrections: list[dict] | None = None, date_document: str | None = None) -> tuple[dict, dict | None]:
    """Le boulanger valide (ses prix sont enregistrés) ou refuse le document.

    Paramètres :
        reponse : « valider » ou « refuser ».
        corrections : les corrections de l'écran Valider.
        date_document : la date corrigée par le boulanger (AAAA-MM-JJ), sinon celle lue.
    Retourne (résultat pour l'écran, facture pour rediger_alertes ou None).

    Corrections demandées par Aïssatou (relecture de la PR #57) :
    - le boulanger n'attend pas l'IA : les alertes sont créées tout de suite
      avec les textes modèles (AgentRedaction(None)). La route fait rédiger
      l'IA ensuite, en arrière-plan (alertes.rediger_alertes) ;
    - rien ne se perd si la base coupe en cours de route : le statut
      « validee » est écrit EN DERNIER. Tant qu'il ne l'est pas, le boulanger
      peut revalider, et chaque étape d'avant ne refait rien si elle a déjà eu
      lieu (lignes déjà enregistrées, alertes déjà créées).
    Chaque étape est une petite fonction nommée (relecture avec la grille de Hakim, #75).
    """
    if reponse not in ("valider", "refuser"):
        raise ValueError(f"Réponse inconnue : {reponse}")
    d = document_de_la_boulangerie(base, document_id)
    if d["statut"] != "en_attente":
        raise DejaTraite()
    lu = d.get("lignes_lues") or {}
    if reponse == "refuser" or "extraction" not in lu:
        # Refuser reste possible pendant la lecture ou après une erreur
        base.modifier("documents", {"statut": "refusee", "traite_le": maintenant()}, id=f"eq.{document_id}")
        return {"statut": "refusee", "nb_lignes": 0, "nb_alertes": 0}, None
    verifier_ordre(base, d)

    normalise, lignes = lignes_validees(lu, d["type_document"], corrections, date_document)
    if not lignes:
        # Sinon : un faux fournisseur « Fournisseur inconnu » et un document vide
        # dans l'Historique (bug trouvé en test le 18/12). Refuser reste possible.
        raise DocumentVide()
    fournisseur = trouver_ou_creer_fournisseur(base, d["boulangerie_id"], normalise["fournisseur"])
    # 1. Les prix ; 2. les alertes (factures seulement)
    enregistrer_lignes(base, d, normalise, lignes, fournisseur)
    alertes, facture = alertes_de_la_facture(base, d, normalise, lignes, fournisseur)
    # 3. EN DERNIER : le document passe « validee ». Avant ce point, une
    # coupure laisse le document « en_attente », et le boulanger peut revalider.
    base.modifier("documents", {"statut": "validee", "traite_le": maintenant(), "fournisseur_id": fournisseur["id"],
                                "date_document": normalise["date_document"], "corrections": corrections or None},
                  id=f"eq.{document_id}")
    return {"statut": "validee", "nb_lignes": len(lignes), "nb_alertes": len(alertes)}, (facture if alertes else None)


def verifier_ordre(base: BaseDonnees, d: dict) -> None:
    """Lève PlusAncienEnAttente si un document plus ancien du même fournisseur attend.

    L'écran désactive déjà « Valider » ; le serveur fait respecter la règle (autre onglet...).
    """
    ici = next(f for f in fiches_en_attente(base, d["boulangerie_id"]) if f["id"] == d["id"])
    if ici["attendre"]:
        raise PlusAncienEnAttente(ici["attendre"])


def lignes_validees(lu: dict, type_document: str, corrections: list[dict] | None,
                    date_document: str | None) -> tuple[dict, list[dict]]:
    """Les calculs, refaits sur la lecture corrigée (l'IA a lu, le code calcule).

    Retourne (document normalisé, lignes à enregistrer sans les lignes ignorées).
    """
    lignes_brutes, ignorees = appliquer_corrections(lu["extraction"], corrections)
    extraction = {**lu["extraction"], "lignes": lignes_brutes}
    # La date corrigée à la validation, sinon celle corrigée avant (corriger_date)
    date_document = date_document or lu.get("date_corrigee")
    if date_document:
        extraction["date"] = date_document
    normalise = normaliser_document(extraction, type_document, fournisseur_saisi=lu.get("fournisseur_saisi"))
    # Choix : on garde le numéro d'origine de chaque ligne (i) pour retrouver
    # sa correction, puis on retire les lignes ignorées (livraison, consigne...).
    lignes = []
    for i, l in enumerate(normalise["lignes"]):
        if i in ignorees:
            continue
        if lignes_brutes[i].get("corrigee"):
            l["motif_doute"] = ", ".join(filter(None, [l["motif_doute"], "corrigée par le boulanger"]))
        lignes.append(l)
    return normalise, lignes


def enregistrer_lignes(base: BaseDonnees, d: dict, normalise: dict, lignes: list[dict], fournisseur: dict) -> None:
    """1. Les prix validés, dans lignes_facture ou lignes_devis.

    Choix : si une validation précédente a été coupée après cette étape, les
    lignes sont déjà là : on ne les ajoute pas une 2e fois (idempotence).
    """
    table, colonnes = TABLES_LIGNES[d["type_document"]], COLONNES_LIGNES[d["type_document"]]
    if not lignes or base.lire(table, document_id=f"eq.{d['id']}"):
        return
    commun = {"boulangerie_id": d["boulangerie_id"], "document_id": d["id"], "fournisseur_id": fournisseur["id"],
              "numero_document": normalise["numero_document"], "date_document": normalise["date_document"]}
    base.ajouter(table, [{**commun, **{c: l.get(c) for c in colonnes}} for l in lignes])


def alertes_de_la_facture(base: BaseDonnees, d: dict, normalise: dict, lignes: list[dict],
                          fournisseur: dict) -> tuple[list[dict], dict | None]:
    """2. Les alertes (#31) : seulement pour une facture, car un devis n'est pas un prix payé.

    Le devis sert de point de comparaison aux factures suivantes. Textes modèles
    tout de suite (sans IA) : creer_alertes() ne les crée qu'une fois par
    document, même si on revalide après une coupure.
    Retourne (alertes créées, facture pour la rédaction en arrière-plan).
    """
    if d["type_document"] != "facture" or not lignes:
        return [], None
    boulangerie = boulangerie_courante(base)
    facture = {"id": d["id"], "fournisseur": fournisseur["nom"], "fournisseur_id": fournisseur["id"],
               "numero_document": normalise["numero_document"], "date_document": normalise["date_document"],
               "lignes": lignes, "boulangerie": boulangerie}
    return creer_alertes(base, boulangerie, facture, AgentRedaction(None)), facture


