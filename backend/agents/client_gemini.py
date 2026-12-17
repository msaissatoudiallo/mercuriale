"""Client Gemini (ticket #23 : benchmark des modèles d'IA).

Attention légale (relevée par Melvyn, #23) : les conditions d'utilisation de
l'API Gemini (https://ai.google.dev/gemini-api/terms, depuis le 23/03/2026)
interdisent le niveau gratuit aux utilisateurs situés dans l'UE, en Suisse ou
au Royaume-Uni : seule l'offre payante est autorisée pour ce public. Notre
produit vise des boulangers français : ce client ne devrait pas tourner sur
le niveau gratuit en production, voir docs/BENCHMARK_IA.md.
"""

from google import genai
from google.genai import types

from .agent import ClientIA


class ClientGemini(ClientIA):
    nom = "Gemini"

    def __init__(self, cle_api: str, modele: str = "gemini-3.8-flash"):
        super().__init__(modele)
        self.client = genai.Client(api_key=cle_api)

    def envoyer(self, systeme: str, consigne: str, temperature: float,
                fichier: bytes | None = None, type_mime: str | None = None) -> str:
        contenu = [consigne]
        if fichier is not None:
            contenu.append(types.Part.from_bytes(data=fichier, mime_type=type_mime))
        réponse = self.client.models.generate_content(
            model=self.modele,
            contents=contenu,
            config=types.GenerateContentConfig(
                system_instruction=systeme,
                temperature=temperature,
                response_mime_type="application/json",
            ),
        )
        return réponse.text
