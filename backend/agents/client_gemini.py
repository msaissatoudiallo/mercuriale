"""Client Gemini (ticket #23 : benchmark des modèles d'IA).

Attention légale (relevée par Melvyn, #23) : les conditions d'utilisation de
l'API Gemini (https://ai.google.dev/gemini-api/terms, depuis le 23/03/2026)
interdisent le niveau gratuit aux utilisateurs situés dans l'UE, en Suisse ou
au Royaume-Uni : seule l'offre payante est autorisée pour ce public. Notre
produit vise des boulangers français : ce client ne devrait pas tourner sur
le niveau gratuit en production, voir docs/BENCHMARK_IA.md.
"""

import logging

from google import genai
from google.genai import types

from .agent import ClientIA, ErreurAgent

journal = logging.getLogger(__name__)

# Résolutions d'image acceptées par Gemini (doc « Media resolution »)
RESOLUTIONS = ("low", "medium", "high")

# Erreurs pour lesquelles un AUTRE modèle peut répondre :
# - 500 et 503 : modèle saturé (« This model is currently experiencing high demand ») ;
# - 429 : limite de débit atteinte. Ajout (mesure du 18/12) : les limites
#   varient selon le modèle (doc Google « Rate limits », lue le 18/12) et,
#   pendant la mesure, gemini-3.6-flash lisait sans erreur pendant que
#   gemini-3.5-flash-lite était bloqué en 429. Le secours a donc sa propre limite.
CODES_SECOURS = (429, 500, 503)


class ClientGemini(ClientIA):
    nom = "Gemini"

    def __init__(self, cle_api: str, modele: str = "gemini-3.6-flash",
                 modeles_secours: list[str] | tuple[str, ...] = ("gemini-3.8-flash",),
                 resolution_image: str | None = None):
        """Prépare le client.

        Ajout #19 (Melvyn) : modeles_secours, et gemini-3.6-flash en principal.
        Le 17/12, gemini-3.8-flash (choix du benchmark #23) a été saturé
        (erreur 503) de 16:53 à 18:12, pendant que gemini-3.6-flash lisait la
        même facture en 40 à 77 s, avec les mêmes prix. Les deux sont « Stable »
        dans la documentation de Google (page Models, lue le 17/12), sans date
        d'arrêt annoncée, et lisent images et PDF. La saturation touche un
        modèle à la fois : si le principal est saturé, on essaie aussitôt le
        suivant. Réglable dans le .env (IA_MODELE, IA_MODELES_SECOURS).

        Ajout (Melvyn, suite du #18) : resolution_image, « low », « medium » ou
        « high » (IA_RESOLUTION_IMAGE dans le .env). None = choix de Google.
        Moins de détails = moins de jetons à lire, donc peut-être plus rapide,
        mais un chiffre peut être mal lu. Réglage de mesure, désactivé par défaut.
        Lève ErreurAgent si la valeur n'est pas l'une des trois.
        """
        super().__init__(modele)
        self.modeles_secours = [m for m in modeles_secours if m and m != modele]
        # Le modèle qui a vraiment répondu, pour la trace (documents.modele_ia)
        self.modele_utilise = modele
        self.client = genai.Client(api_key=cle_api)
        # Choix : on vérifie la valeur ici, avec un message clair. Sans cela, une
        # faute de frappe dans le .env (« basse ») donnerait une erreur Python
        # incompréhensible au moment de lire la première facture.
        if resolution_image and resolution_image not in RESOLUTIONS:
            raise ErreurAgent(f"IA_RESOLUTION_IMAGE : « {resolution_image} » inconnu. "
                              f"Valeurs possibles : {', '.join(RESOLUTIONS)}, ou vide.")
        self.resolution_image = (
            getattr(types.MediaResolution, f"MEDIA_RESOLUTION_{resolution_image.upper()}")
            if resolution_image else None
        )

    @staticmethod
    def autre_modele_possible(erreur: Exception) -> bool:
        """Vrai si un autre modèle peut répondre : saturation ou limite de débit (voir CODES_SECOURS).

        Une erreur de clé (400, 403) serait la même partout : pas de secours.
        """
        return getattr(erreur, "code", None) in CODES_SECOURS

    def envoyer(self, systeme: str, consigne: str, temperature: float,
                fichier: bytes | None = None, type_mime: str | None = None) -> str:
        """Envoie la demande au modèle principal, puis aux modèles de secours s'il est saturé ou limité.

        Choix : on ne passe au suivant que sur une saturation (500, 503) ou une
        limite de débit (429), propres à chaque modèle. Une erreur de clé
        serait la même sur tous les modèles : on la fait remonter tout de suite.
        """
        modeles = [self.modele, *self.modeles_secours]
        for rang, modele in enumerate(modeles):
            try:
                texte = self._appeler(modele, systeme, consigne, temperature, fichier, type_mime)
            except Exception as erreur:  # chaque version de la bibliothèque a ses classes d'erreur
                if rang == len(modeles) - 1 or not self.autre_modele_possible(erreur):
                    raise
                journal.warning("%s indisponible (code %s), essai avec %s.",
                                modele, getattr(erreur, "code", "?"), modeles[rang + 1])
                continue
            self.modele_utilise = modele
            return texte
        raise AssertionError("inaccessible")  # la boucle rend ou lève toujours

    def _appeler(self, modele: str, systeme: str, consigne: str, temperature: float,
                 fichier: bytes | None, type_mime: str | None) -> str:
        """Un appel à un modèle Gemini donné (code d'Audrey, #23)."""
        contenu = [consigne]
        if fichier is not None:
            contenu.append(types.Part.from_bytes(data=fichier, mime_type=type_mime))
        réponse = self.client.models.generate_content(
            model=modele,
            contents=contenu,
            config=types.GenerateContentConfig(
                system_instruction=systeme,
                temperature=temperature,
                response_mime_type="application/json",
                # Ajout #18 (Melvyn) : réflexion au plus bas. Gemini 3.x Flash
                # « réfléchit » par défaut (niveau medium), ce qui est inutile
                # pour recopier une facture et rallonge l'attente. La doc
                # Gemini (page « Thinking ») décrit « low » comme « Fewest
                # tokens, lowest latency » ; « minimal » n'existe pas pour ce
                # modèle. Premier essai réel sans ce réglage : 335 s.
                thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.LOW),
                # None = choix de Google (voir __init__)
                media_resolution=self.resolution_image,
            ),
        )
        return réponse.text
