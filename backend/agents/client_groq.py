"""Client Groq (ticket #23 : benchmark des modèles d'IA).

État au 17/12/2026 (vérifié en direct, pas seulement dans la doc) : plus
aucun modèle de la liste `/v1/models` n'accepte d'image. Le dernier modèle de
vision (llama-3.2-90b-vision-preview, puis Llama 4 Scout) est décommissionné.
Le modèle restant le plus proche (qwen/qwen3.8-27b) est en statut
« Preview », déconseillé en production par Groq — et dans nos tests, le seul
modèle réellement accessible (openai/gpt-oss-120b) refuse tout contenu non
textuel. Ce client est donc écrit pour le jour où Groq proposera de nouveau
un modèle de vision stable, mais n'est pas utilisable aujourd'hui.
"""

from groq import Groq

from .agent import ClientIA


class ClientGroq(ClientIA):
    nom = "Groq"

    def __init__(self, cle_api: str, modele: str = "qwen/qwen3.8-27b"):
        super().__init__(modele)
        self.client = Groq(api_key=cle_api)

    def envoyer(self, systeme: str, consigne: str, temperature: float,
                fichier: bytes | None = None, type_mime: str | None = None) -> str:
        import base64

        contenu = [{"type": "text", "text": consigne}]
        if fichier is not None:
            données = base64.b64encode(fichier).decode("ascii")
            contenu.append({"type": "image_url", "image_url": {"url": f"data:{type_mime};base64,{données}"}})
        réponse = self.client.chat.completions.create(
            model=self.modele,
            temperature=temperature,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": systeme},
                {"role": "user", "content": contenu},
            ],
        )
        return réponse.choices[0].message.content
