"""Essai réel de l'agent de lecture sur un document (ticket #18).

Envoie UN document à l'IA choisie dans le .env (IA_FOURNISSEUR, IA_MODELE,
et la clé du fournisseur), puis affiche ce que l'IA a lu et les prix au kilo
calculés par calculs.py. Sert à vérifier, avec une vraie clé, que le prompt,
l'agent et le client marchent ensemble.

Pourquoi un document à la fois : le niveau gratuit de Gemini est limité à
20 requêtes par jour (constaté au #23). On choisit donc ses essais.

Lancer (depuis le dossier backend/) :
    python essai_lecture.py ../reference/documents-test/photo-facture-01.jpeg facture
    python essai_lecture.py ../reference/documents-test/M1_tarif_Cash-Pro-Nord.pdf devis
"""

import sys
import time
from pathlib import Path

from agents.agent import ErreurAgent
from agents.agent_lecture import TYPES_ANNONCES, AgentLecture
from agents.choix_client import creer_client
from calculs import normaliser_document


def afficher(resultat: dict, document: dict, duree: float) -> None:
    """Affiche le résultat lisiblement dans le terminal.

    Paramètres :
        resultat : ce que rend AgentLecture.lire() (ce que l'IA a lu).
        document : ce que rend calculs.normaliser_document() (les calculs).
        duree : le temps de la lecture, en secondes.
    """
    print(f"Modèle : {resultat['modele']} ({duree:.1f} s)")
    print(f"Type annoncé : {resultat['type_annonce']} · type lu : {resultat['type_lu']}"
          f" · bon type : {'oui' if resultat['bon_type'] else 'NON'}")
    print(f"Fournisseur : {document['fournisseur']} · n° {document['numero_document']}"
          f" · date {document['date_document']} · image {document['qualite_image']}")
    print(f"{document['nb_lignes']} lignes, dont {document['nb_doutes']} à vérifier :")
    for ligne in document["lignes"]:
        prix = ligne["prix_par_unite_base"]
        # Choix : on affiche le prix calculé par le code, jamais un prix de l'IA.
        prix_txt = f"{prix:.2f} €/{ligne['unite_base']}" if prix is not None else "incalculable"
        doute = f"  ⚠ {ligne['motif_doute']}" if ligne["doute"] else ""
        print(f"  - {ligne['produit']} : {prix_txt}{doute}")
    for message in document["avertissements"]:
        print(f"Avertissement : {message}")


def chronometrer(client) -> None:
    """Affiche la durée de chaque appel à l'IA pendant l'essai.

    Pourquoi : le premier essai réel a duré 335 s. Si l'agent fait un
    deuxième essai (réponse illisible), on le voit ici : deux lignes au
    lieu d'une. Choix : on enveloppe la méthode envoyer() du client
    seulement dans ce script, pour ne rien changer au code du produit.

    Paramètre :
        client : le client d'IA créé par creer_client().
    """
    envoyer_original = client.envoyer

    def envoyer_chronometre(*args, **kwargs):
        debut = time.monotonic()
        try:
            return envoyer_original(*args, **kwargs)
        finally:
            print(f"  (appel à l'IA : {time.monotonic() - debut:.1f} s)")

    client.envoyer = envoyer_chronometre


def main() -> int:
    """Lit le document donné en argument et affiche le résultat.

    Retourne le code de sortie du programme : 0 si la lecture a réussi,
    1 sinon (erreur claire affichée, sans la longue trace Python).
    """
    if len(sys.argv) != 3 or sys.argv[2] not in TYPES_ANNONCES:
        print("Usage : python essai_lecture.py <fichier> <facture|devis>")
        return 1
    chemin, type_annonce = Path(sys.argv[1]), sys.argv[2]
    if not chemin.is_file():
        print(f"Fichier introuvable : {chemin}")
        return 1

    try:
        client = creer_client()
        chronometrer(client)
        agent = AgentLecture(client)
        debut = time.monotonic()
        resultat = agent.lire(chemin.read_bytes(), type_annonce)
        duree = time.monotonic() - debut
    except ErreurAgent as exc:
        # Erreur prévue par notre code (clé manquante, JSON illisible...) :
        # le message dit déjà quoi corriger.
        print(f"Échec : {exc}")
        return 1
    except Exception as exc:  # erreur du fournisseur (quota, 503...) : on l'affiche telle quelle
        print(f"Erreur du fournisseur d'IA : {type(exc).__name__} : {exc}")
        return 1

    # L'IA a lu, le code calcule : les prix au kilo viennent de calculs.py.
    document = normaliser_document(resultat["extraction"], type_annonce)
    afficher(resultat, document, duree)
    return 0


if __name__ == "__main__":
    sys.exit(main())
