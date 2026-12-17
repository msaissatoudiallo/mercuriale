"""Agent Groq : lecture de documents (ticket #23).

Modèle gratuit (clé console.groq.com), celui utilisé par Hakim dans son
cours du 16/12. Pays de traitement : Groq indique traiter aux États-Unis
(voir leur politique de confidentialité) — à vérifier et noter dans
docs/BENCHMARK_IA.md pour l'argument RGPD.
"""

from groq import Groq

from .agent import Agent


class AgentGroq(Agent):
    nom_fournisseur = "Groq"
    modele = "llama-3.2-90b-vision-preview"

    def __init__(self, cle_api: str, modele: str | None = None):
        super().__init__(cle_api)
        if modele:
            self.modele = modele
        self.client = Groq(api_key=self.cle_api)

    def _appeler_modele(self, chemin_image: str, prompt: str) -> str:
        données, type_mime = self.encoder_image_base64(chemin_image)
        réponse = self.client.chat.completions.create(
            model=self.modele,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{type_mime};base64,{données}"}},
                    ],
                }
            ],
        )
        return réponse.choices[0].message.content
