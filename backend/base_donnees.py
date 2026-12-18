"""Accès à la base Supabase (ticket #31, base créée au #22).

Supabase met à disposition une adresse web par table (API REST). Ce module
l'appelle avec httpx2 : lire, ajouter, modifier, rien d'autre.

Choix : pas de bibliothèque supabase-py. Nous n'avons besoin que de trois
opérations, et httpx2 est déjà installé (google-genai s'en sert).

Sécurité : la clé du serveur (SUPABASE_KEY) reste dans le .env ou dans les
variables de Render. Elle n'est jamais renvoyée aux écrans ni écrite dans les
journaux. Le RLS étant activé sans aucune règle, seule cette clé ouvre la base.
"""

import logging
import os

import httpx2 as httpx

import config  # noqa: F401  (son chargement lit le fichier .env)

journal = logging.getLogger(__name__)

# Au-delà, on prévient le boulanger plutôt que de le faire attendre
DELAI_SECONDES = 10


class ErreurBase(Exception):
    """La base ne répond pas, ou a refusé la demande. Message lisible par le boulanger."""

    def __init__(self, message: str, conflit: bool = False):
        """conflit : vrai si la ligne existe déjà (ex. deux décisions pour une alerte)."""
        super().__init__(message)
        self.conflit = conflit


class BaseDonnees:
    """Les trois opérations dont le serveur a besoin."""

    def __init__(self, url: str, cle: str, transport: httpx.BaseTransport | None = None):
        """Prépare la connexion.

        Paramètres :
            url, cle : les réglages Supabase.
            transport : remplacé dans les tests, pour répondre sans réseau.
        """
        adresse = url.strip().rstrip("/").removesuffix("/rest/v1")
        self.client = httpx.Client(
            base_url=f"{adresse}/rest/v1/",
            headers={"apikey": cle.strip(), "Authorization": f"Bearer {cle.strip()}"},
            timeout=DELAI_SECONDES,
            transport=transport,
        )

    def _appeler(self, methode: str, table: str, **options) -> list[dict]:
        """Envoie la demande et transforme toute erreur technique en ErreurBase."""
        try:
            reponse = self.client.request(methode, table, **options)
        except httpx.HTTPError as erreur:
            journal.error("Base injoignable (%s, table %s)", type(erreur).__name__, table)
            raise ErreurBase("La base de données ne répond pas. Réessayez dans un instant.") from erreur
        if reponse.is_error:
            journal.error("Base : erreur %s pour %s %s", reponse.status_code, methode, table)
            raise ErreurBase("La base de données a refusé la demande.", conflit=reponse.status_code == 409)
        return reponse.json()

    def lire(self, table: str, **filtres: str) -> list[dict]:
        """Lit des lignes. Les filtres suivent la syntaxe de Supabase.

        Exemple : lire("alertes", id="eq.12", order="created_at.desc", limit="1")
        """
        return self._appeler("GET", table, params={"select": "*", **filtres})

    def ajouter(self, table: str, lignes: dict | list[dict]) -> list[dict]:
        """Ajoute une ou plusieurs lignes et les rend avec leur identifiant."""
        return self._appeler("POST", table, json=lignes, headers={"Prefer": "return=representation"})

    def modifier(self, table: str, valeurs: dict, **filtres: str) -> list[dict]:
        """Modifie les lignes qui correspondent aux filtres, et les rend.

        Choix : sans filtre, on refuse, car toute la table serait modifiée.
        """
        if not filtres:
            raise ValueError("Un filtre est obligatoire pour modifier.")
        return self._appeler("PATCH", table, json=valeurs, params=filtres,
                             headers={"Prefer": "return=representation"})

    def supprimer(self, table: str, **filtres: str) -> list[dict]:
        """Supprime les lignes qui correspondent aux filtres, et rend celles supprimées.

        Choix : sans filtre, on refuse, car toute la table serait vidée.
        """
        if not filtres:
            raise ValueError("Un filtre est obligatoire pour supprimer.")
        return self._appeler("DELETE", table, params=filtres, headers={"Prefer": "return=representation"})


_base: BaseDonnees | None = None


def obtenir_base() -> BaseDonnees:
    """La base réglée dans le .env (une seule connexion, créée au premier besoin).

    Choix : on vérifie les réglages ici et non au démarrage. Le serveur démarre
    donc même sans Supabase, et /health continue de répondre.
    """
    global _base
    if _base is None:
        url = os.getenv("SUPABASE_URL", "").strip()
        cle = os.getenv("SUPABASE_KEY", "").strip()
        if not url or not cle or "VOTRE_" in url + cle:
            journal.error("SUPABASE_URL ou SUPABASE_KEY manque (.env ou variables de Render).")
            raise ErreurBase("La base de données n'est pas encore réglée sur le serveur.")
        _base = BaseDonnees(url, cle)
    return _base
