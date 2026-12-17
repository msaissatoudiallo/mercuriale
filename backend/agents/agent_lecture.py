"""Agent de lecture des factures et des devis (ticket #18).

Il reçoit la photo ou le PDF envoyé par le boulanger, le fait lire par l'IA,
et rend ce qui est imprimé, ligne par ligne, en JSON. Il dit aussi ce qu'est
vraiment le document (facture, devis ou autre), pour refuser un document
envoyé dans la mauvaise entrée du Scanner (décision du call CMO du 16/12).

Ce qu'il ne fait PAS : aucun calcul. Les prix au kilo, les contrôles et les
alertes sont faits ensuite par backend/calculs.py (#20), qui comprend
directement la réponse de cet agent (mêmes champs que le workflow des CMO).
"""

from .agent import Agent, ClientIA, ErreurAgent

# Les deux entrées du Scanner (écran #21)
TYPES_ANNONCES = ("facture", "devis")

# Ce que l'IA peut répondre dans type_document_lu
TYPES_LUS = ("facture", "devis", "autre")

# Formats acceptés. Choix : ceux que les fournisseurs d'IA savent lire et
# que le Scanner propose (photo ou PDF).
TYPES_MIME_ACCEPTES = ("image/jpeg", "image/png", "image/webp", "application/pdf")

# Taille maximum d'un document. Choix : 10 Mo, la même limite que l'écran
# Scanner (#21), et bien en dessous de la limite de 20 Mo par demande donnée
# par les fournisseurs (documentation Gemini et Groq).
TAILLE_MAX = 10 * 1024 * 1024

# Nombre maximum de produits connus envoyés à l'IA. Choix : 150, comme les
# CMO : assez pour une boulangerie, sans alourdir chaque demande.
PRODUITS_CONNUS_MAX = 150


class AgentLecture(Agent):
    """Lit une facture ou un devis et rend ses lignes de prix en JSON."""

    def __init__(self, client: ClientIA):
        """Branche l'agent sur un fournisseur d'IA et charge ses deux prompts.

        Choix : les prompts sont lus une seule fois, à la création de
        l'agent, plutôt qu'à chaque document.
        """
        super().__init__(client)
        self.systeme = self.lire_prompt("lecture_systeme.txt")
        self.modele_consigne = self.lire_prompt("lecture_document.txt")

    def preparer_consigne(self, type_annonce: str, fournisseur_saisi: str | None = None,
                          produits_connus: list[str] | None = None) -> str:
        """Remplit le prompt avec les informations de ce document.

        produits_connus : les noms déjà utilisés par la boulangerie. L'IA
        reprend le même nom quand c'est le même article : c'est ce qui permet
        de comparer les prix d'une facture à l'autre (choix des CMO).
        """
        noms = sorted({p.strip() for p in (produits_connus or []) if p and p.strip()})[:PRODUITS_CONNUS_MAX]
        return self.remplir(
            self.modele_consigne,
            type_annonce=type_annonce,
            fournisseur_saisi=(fournisseur_saisi or "").strip() or "non précisé",
            produits_connus=" ; ".join(noms) or "aucun pour l'instant",
        )

    @staticmethod
    def verifier_extraction(donnees: dict) -> dict:
        """Contrôle la forme de la réponse de l'IA (aucun calcul ici).

        - type_document_lu : ramené à « facture », « devis » ou « autre »,
          ou None si l'IA ne l'a pas donné ;
        - lignes : une liste d'objets, avec au moins une ligne, sauf si le
          document n'est ni une facture ni un devis (« autre » : rien à lire).

        Lève ErreurAgent si la réponse est inutilisable : l'agent redemande
        alors une fois à l'IA.
        """
        type_lu = str(donnees.get("type_document_lu") or "").strip().lower()
        donnees["type_document_lu"] = type_lu if type_lu in TYPES_LUS else None

        lignes = donnees.get("lignes")
        if lignes is None:
            lignes = []
        if not isinstance(lignes, list) or not all(isinstance(ligne, dict) for ligne in lignes):
            raise ErreurAgent("Réponse illisible : les lignes ne sont pas une liste.")
        donnees["lignes"] = lignes
        if not lignes and donnees["type_document_lu"] != "autre":
            # Même message que les CMO
            raise ErreurAgent("Aucune ligne de produit trouvée.")
        return donnees

    def lire(self, contenu: bytes, type_annonce: str, fournisseur_saisi: str | None = None,
             produits_connus: list[str] | None = None) -> dict:
        """Lit un document et rend ce qui y est imprimé.

        Paramètres :
            contenu : le fichier envoyé, en octets.
            type_annonce : l'entrée du Scanner utilisée, « facture » ou « devis ».
            fournisseur_saisi : le fournisseur indiqué par le boulanger (facultatif).
            produits_connus : les noms de produits déjà connus (facultatif).
        Retourne un dictionnaire :
            extraction : la réponse de l'IA, au format attendu par
                calculs.normaliser_document() ;
            type_annonce, type_lu : le type choisi et le type lu par l'IA ;
            bon_type : faux si le document n'est pas du type annoncé
                (l'écran propose alors de le renvoyer dans l'autre entrée) ;
            type_mime : le format du fichier ;
            modele : le fournisseur et le modèle, pour la trace
                (colonne documents.modele_ia de la base).
        Lève :
            ErreurAgent avec un message clair (fichier trop gros, format
            inconnu, lecture impossible).
        """
        if type_annonce not in TYPES_ANNONCES:
            raise ErreurAgent(f"Type inconnu : « {type_annonce} ». Choisissez Facture ou Devis.")
        if not contenu:
            raise ErreurAgent("Le fichier est vide.")
        if len(contenu) > TAILLE_MAX:
            raise ErreurAgent("Le fichier dépasse 10 Mo. Envoyez une photo moins lourde.")
        type_mime = self.type_mime(contenu)
        if type_mime not in TYPES_MIME_ACCEPTES:
            raise ErreurAgent("Format non reconnu. Envoyez une photo (JPEG, PNG, WebP) ou un PDF.")

        consigne = self.preparer_consigne(type_annonce, fournisseur_saisi, produits_connus)
        extraction = self.demander_json(self.systeme, consigne, contenu, type_mime, self.verifier_extraction)

        type_lu = extraction["type_document_lu"]
        # Choix : si l'IA n'a pas donné le type (None), on fait confiance au
        # boulanger plutôt que de refuser un document peut-être correct.
        bon_type = type_lu is None or type_lu == type_annonce
        return {
            "extraction": extraction,
            "type_annonce": type_annonce,
            "type_lu": type_lu,
            "bon_type": bon_type,
            "type_mime": type_mime,
            # getattr : seul le client Gemini a des modèles de secours (#19)
            "modele": f"{self.client.nom}/{getattr(self.client, 'modele_utilise', None) or self.client.modele}",
        }
