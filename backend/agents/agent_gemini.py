"""Agent Gemini : lecture de documents (ticket #23).

Modèle gratuit (clé Google AI Studio). Pays de traitement : les serveurs
Gemini API (generativelanguage.googleapis.com) sont aux États-Unis par
défaut, sauf à utiliser Vertex AI avec une région Europe explicite — voir
docs/BENCHMARK_IA.md.
"""

import base64

from google import genai
from google.genai import types

from .agent import Agent


class AgentGemini(Agent):
    nom_fournisseur = "Gemini"
    modele = "gemini-3.8-flash"

    def __init__(self, cle_api: str, modele: str | None = None):
        super().__init__(cle_api)
        if modele:
            self.modele = modele
        self.client = genai.Client(api_key=self.cle_api)

    def _appeler_modele(self, chemin_image: str, prompt: str) -> str:
        données, type_mime = self.encoder_image_base64(chemin_image)
        réponse = self.client.models.generate_content(
            model=self.modele,
            contents=[
                prompt,
                types.Part.from_bytes(data=base64.b64decode(données), mime_type=type_mime),
            ],
            config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"),
        )
        return réponse.text
