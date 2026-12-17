"""Client Mistral (ticket #23 : benchmark des modèles d'IA).

État au 17/12/2026 : les anciens modèles de vision en chat (Pixtral,
mistral-small-2506, mistral-medium-2508) sont retirés. Les PDF ne passent pas
par le chat : il faudrait l'endpoint OCR dédié (/v1/ocr, mistral-ocr-latest),
qui a une forme de réponse différente (texte/markdown, pas notre JSON) — non
implémenté ici faute de temps, à faire si Mistral est retenu.

Ce client utilise mistral-small-latest (chat avec image), qui existe encore
dans la liste des modèles. Mais l'API refuse toute requête, même un simple
texte sans image, avec une erreur 402 "vous avez besoin d'un abonnement" :
il faut une carte bancaire enregistrée sur le compte pour activer l'API,
contrairement à Gemini et Groq. Vérifié en direct, voir docs/BENCHMARK_IA.md.
"""

from mistralai.client import Mistral

from .agent import ClientIA


class ClientMistral(ClientIA):
    nom = "Mistral"

    def __init__(self, cle_api: str, modele: str = "mistral-small-latest"):
        super().__init__(modele)
        self.client = Mistral(api_key=cle_api)

    def envoyer(self, systeme: str, consigne: str, temperature: float,
                fichier: bytes | None = None, type_mime: str | None = None) -> str:
        import base64

        contenu = [{"type": "text", "text": consigne}]
        if fichier is not None:
            données = base64.b64encode(fichier).decode("ascii")
            contenu.append({"type": "image_url", "image_url": f"data:{type_mime};base64,{données}"})
        réponse = self.client.chat.complete(
            model=self.modele,
            temperature=temperature,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": systeme},
                {"role": "user", "content": contenu},
            ],
        )
        return réponse.choices[0].message.content
