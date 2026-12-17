"""Agent Mistral : lecture de documents (ticket #23).

Modèle gratuit (clé console.mistral.ai, niveau "La Plateforme" gratuit).
Entreprise française/européenne : pays de traitement à vérifier mais c'est
l'argument RGPD le plus favorable des 3 — voir docs/BENCHMARK_IA.md.
"""

from mistralai.client import Mistral

from .agent import Agent


class AgentMistral(Agent):
    nom_fournisseur = "Mistral"
    modele = "pixtral-12b-2409"

    def __init__(self, cle_api: str, modele: str | None = None):
        super().__init__(cle_api)
        if modele:
            self.modele = modele
        self.client = Mistral(api_key=self.cle_api)

    def _appeler_modele(self, chemin_image: str, prompt: str) -> str:
        données, type_mime = self.encoder_image_base64(chemin_image)
        réponse = self.client.chat.complete(
            model=self.modele,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": f"data:{type_mime};base64,{données}"},
                    ],
                }
            ],
        )
        return réponse.choices[0].message.content
