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

from .agent import ClientIA

journal = logging.getLogger(__name__)

# Codes d'une API saturée (« This model is currently experiencing high demand »)
CODES_SATURATION = (500, 503)


class ClientGemini(ClientIA):
    nom = "Gemini"

    def __init__(self, cle_api: str, modele: str = "gemini-3.6-flash",
                 modeles_secours: list[str] | tuple[str, ...] = ("gemini-3.8-flash",)):
        """Prépare le client.

        Ajout #19 (Melvyn) : modeles_secours, et gemini-3.6-flash en principal.
        Le 17/12, gemini-3.8-flash (choix du benchmark #23) a été saturé
        (erreur 503) de 16:53 à 18:12, pendant que gemini-3.6-flash lisait la
        même facture en 40 à 77 s, avec les mêmes prix. Les deux sont « Stable »
        dans la documentation de Google (page Models, lue le 17/12), sans date
        d'arrêt annoncée, et lisent images et PDF. La saturation touche un
        modèle à la fois : si le principal est saturé, on essaie aussitôt le
        suivant. Réglable dans le .env (IA_MODELE, IA_MODELES_SECOURS).
        """
        super().__init__(modele)
        self.modeles_secours = [m for m in modeles_secours if m and m != modele]
        # Le modèle qui a vraiment répondu, pour la trace (documents.modele_ia)
        self.modele_utilise = modele
        self.client = genai.Client(api_key=cle_api)

    @staticmethod
    def est_saturation(erreur: Exception) -> bool:
        """Vrai si Google refuse parce que le modèle est saturé (pas une erreur de clé ou de quota)."""
        return getattr(erreur, "code", None) in CODES_SATURATION

    def envoyer(self, systeme: str, consigne: str, temperature: float,
                fichier: bytes | None = None, type_mime: str | None = None) -> str:
        """Envoie la demande au modèle principal, puis aux modèles de secours s'il est saturé.

        Choix : on ne passe au suivant QUE sur une saturation. Une erreur de
        clé (403) ou de quota (429) serait la même sur tous les modèles : on
        la fait remonter tout de suite, sans user le quota des autres.
        """
        modeles = [self.modele, *self.modeles_secours]
        for rang, modele in enumerate(modeles):
            try:
                texte = self._appeler(modele, systeme, consigne, temperature, fichier, type_mime)
            except Exception as erreur:  # chaque version de la bibliothèque a ses classes d'erreur
                if rang == len(modeles) - 1 or not self.est_saturation(erreur):
                    raise
                journal.warning("%s saturé, essai avec %s.", modele, modeles[rang + 1])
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
            ),
        )
        return réponse.text
