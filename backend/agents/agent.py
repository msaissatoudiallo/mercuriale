"""Classe mère des agents IA de Mercuriale (ticket #18).

Un agent = une tâche confiée à l'IA (lire un document, rédiger un message...).
Cette classe regroupe ce que tous les agents font de la même façon :
- envoyer une consigne à l'IA, avec la température à 0 ;
- exiger une réponse en JSON, la vérifier, et redemander une fois si elle est
  illisible ;
- lire les prompts dans backend/prompts/ (jamais écrits dans le code Python).

Choix de conception : l'agent ne sait pas à quel fournisseur d'IA il parle.
Il reçoit un « client » (Mistral, Gemini, Groq...) qui sait seulement envoyer
une demande et rendre le texte répondu. Changer de fournisseur revient donc à
changer de client, sans toucher aux agents. C'est ce qui permet au benchmark
(#23) de comparer les modèles avec exactement le même prompt.
"""

import json
from pathlib import Path
from string import Template

# Dossier des prompts, calculé depuis ce fichier (backend/agents/agent.py) :
# il est trouvé quel que soit le dossier d'où l'on lance le serveur.
DOSSIER_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


class ErreurAgent(Exception):
    """Erreur d'un agent, avec un message compréhensible par le boulanger.

    Choix : une exception à nous, plutôt que les erreurs techniques des
    fournisseurs, pour que les routes (#19) n'aient qu'un seul cas à gérer
    et affichent un message clair à l'écran.
    """


class ClientIA:
    """Interface d'un fournisseur d'IA : ce que chaque client doit savoir faire.

    Chaque fournisseur (Mistral, Gemini, Groq...) aura sa classe enfant, qui
    remplace la méthode envoyer(). Cette classe-ci ne parle à personne : elle
    fixe seulement la forme commune.
    """

    # Nom du fournisseur, pour les messages et la trace (colonne documents.modele_ia)
    nom = "abstrait"

    def __init__(self, modele: str):
        """Garde le nom du modèle à utiliser.

        Choix : le modèle est donné de l'extérieur (lu dans le .env), jamais
        écrit en dur, car les fournisseurs retirent leurs modèles tous les
        quelques mois (vérifié dans leur documentation le 17/12/2026).
        """
        self.modele = modele

    def envoyer(self, systeme: str, consigne: str, temperature: float,
                fichier: bytes | None = None, type_mime: str | None = None) -> str:
        """Envoie une demande à l'IA et rend le texte de sa réponse.

        Paramètres :
            systeme : le rôle de l'IA (prompt « système »).
            consigne : la demande elle-même.
            temperature : 0 pour des réponses stables (réglée par l'agent).
            fichier : la photo ou le PDF à lire, en octets (facultatif).
            type_mime : le type du fichier (image/jpeg, application/pdf...).
        Retourne :
            Le texte répondu, qui doit contenir un objet JSON. Chaque client
            active le mode JSON de son fournisseur quand il existe.
        """
        raise NotImplementedError("Chaque fournisseur d'IA doit écrire sa propre méthode envoyer().")


class Agent:
    """Classe mère : ce que tous les agents IA ont en commun."""

    # Température 0 : l'IA choisit toujours la réponse la plus probable. Pour
    # recopier des chiffres, on veut la même réponse à chaque fois, pas de
    # créativité (règle du ticket #18).
    TEMPERATURE = 0

    # Nombre d'essais si la réponse n'est pas un JSON correct. Choix : 2, comme
    # le workflow des CMO (« maxIterations: 2 ») : une deuxième chance suffit
    # le plus souvent, et au-delà on ferait attendre le boulanger pour rien.
    TENTATIVES = 2

    def __init__(self, client: ClientIA):
        """Branche l'agent sur un fournisseur d'IA (le client)."""
        self.client = client

    # ---------- Outils communs (sans état : @staticmethod, règle du ticket) ----------

    @staticmethod
    def lire_prompt(nom_fichier: str) -> str:
        """Lit un prompt dans backend/prompts/.

        Choix : encodage utf-8 explicite, sinon Windows lirait les accents de
        travers (« Ã© » au lieu de « é »).
        """
        return (DOSSIER_PROMPTS / nom_fichier).read_text(encoding="utf-8")

    @staticmethod
    def remplir(modele: str, **valeurs: str) -> str:
        """Remplace les variables $nom du prompt par leurs valeurs.

        Choix : substitute() et non safe_substitute() : s'il manque une
        valeur, Python s'arrête avec une erreur, au lieu d'envoyer à l'IA un
        prompt avec « $type_annonce » écrit dedans.
        """
        return Template(modele).substitute(**valeurs)

    @staticmethod
    def extraire_json(texte: str) -> dict:
        """Retrouve l'objet JSON dans le texte répondu par l'IA.

        Repris du nœud « 3 · Extraction : contrôle du JSON » des CMO : même
        en mode JSON, certains modèles entourent la réponse de balises
        ```json ... ```. On les retire, puis on garde ce qui va de la
        première accolade ouvrante à la dernière fermante.

        Lève ErreurAgent si le texte ne contient pas un objet JSON lisible.
        """
        sans_balises = (texte or "").replace("```json", "").replace("```JSON", "").replace("```", "")
        debut, fin = sans_balises.find("{"), sans_balises.rfind("}")
        if debut == -1 or fin <= debut:
            raise ErreurAgent("Réponse illisible : aucun objet JSON.")
        try:
            donnees = json.loads(sans_balises[debut:fin + 1])
        except json.JSONDecodeError as erreur:
            raise ErreurAgent(f"Réponse illisible : JSON invalide ({erreur.msg}).") from erreur
        if not isinstance(donnees, dict):
            raise ErreurAgent("Réponse illisible : un objet JSON était attendu.")
        return donnees

    @staticmethod
    def type_mime(contenu: bytes) -> str | None:
        """Devine le type d'un fichier d'après ses premiers octets.

        Choix : on regarde le contenu, pas l'extension du nom (« facture.pdf »
        peut être une photo renommée). Chaque format commence par une
        signature fixe, appelée « nombre magique ».

        Retourne image/jpeg, image/png, image/webp, application/pdf, ou None
        si le format n'est pas reconnu.
        """
        if contenu.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if contenu.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if contenu[:4] == b"RIFF" and contenu[8:12] == b"WEBP":
            return "image/webp"
        if contenu.startswith(b"%PDF"):
            return "application/pdf"
        return None

    # ---------- Appel à l'IA ----------

    def demander_json(self, systeme: str, consigne: str, fichier: bytes | None = None,
                      type_mime: str | None = None, verifier=None) -> dict:
        """Envoie la demande à l'IA et rend sa réponse JSON, vérifiée.

        Paramètres :
            systeme, consigne : les deux prompts.
            fichier, type_mime : le document à lire (facultatif).
            verifier : une fonction qui contrôle le contenu du JSON (par
                exemple « il y a au moins une ligne ») et lève ErreurAgent
                si ce n'est pas bon. Elle peut aussi corriger et rendre les
                données.
        Retourne :
            Le dictionnaire JSON, vérifié.
        Lève :
            ErreurAgent si, après TENTATIVES essais, la réponse reste
            inutilisable. Le message est celui du dernier essai.
        """
        derniere_erreur = None
        for _ in range(self.TENTATIVES):
            try:
                texte = self.client.envoyer(systeme, consigne, self.TEMPERATURE, fichier, type_mime)
                donnees = self.extraire_json(texte)
                return verifier(donnees) if verifier else donnees
            except ErreurAgent as erreur:
                # Réponse mal formée : on redemande (l'IA peut se tromper une fois)
                derniere_erreur = erreur
        raise derniere_erreur
