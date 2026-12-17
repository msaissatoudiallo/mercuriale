"""Benchmark Gemini / Groq / Mistral pour la lecture de documents (ticket #23).

Utilise le jeu de test des CMO (13 documents, accord de Kevin) et sa vérité
terrain (data/raw/jeu-de-test/Verite_terrain_et_resultats.xlsx) pour comparer
les 3 modèles sur : l'exactitude des prix au kg/L (calculés par
backend/calculs.py, jamais par l'IA), la détection des lignes "à vérifier",
la validité du JSON renvoyé, et la rapidité.

Dépendances en plus de data/requirements.txt (pandas, openpyxl, déjà présents
sur la branche data) : PyMuPDF, pour convertir les 3 tarifs PDF en image (les
modèles Groq/Mistral ne lisent que des images, pas des PDF) :
    pip install pymupdf
À reporter dans data/requirements.txt quand les branches data et product se
rejoignent dans dev.

Usage :
    source .venv/bin/activate
    python data/scripts/benchmark_ia.py
"""

import re
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
import os

RACINE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RACINE / "backend"))

from calculs import normaliser_ligne  # noqa: E402  (après sys.path.insert, volontaire)
from agents.agent import Agent  # noqa: E402
from agents.agent_gemini import AgentGemini  # noqa: E402
from agents.agent_groq import AgentGroq  # noqa: E402
from agents.agent_mistral import AgentMistral  # noqa: E402

load_dotenv(RACINE / ".env")

DOSSIER_JEU_DE_TEST = RACINE / "data" / "raw" / "jeu-de-test"
DOSSIER_TARIFS_PDF = RACINE / "data" / "raw" / "documents_test_CMO"
VERITE_TERRAIN = DOSSIER_JEU_DE_TEST / "Verite_terrain_et_resultats.xlsx"
DOSSIER_IMAGES_CONVERTIES = RACINE / "data" / "raw" / "tarifs_convertis_png"

# (fichier image/PDF, type_document pour normaliser_ligne)
DOCUMENTS_TEST = [
    (DOSSIER_JEU_DE_TEST / "T01_Leduc_F-2026-1201.png", "facture"),
    (DOSSIER_JEU_DE_TEST / "T02_Moulin_MV-2026-0412.png", "facture"),
    (DOSSIER_JEU_DE_TEST / "T03_Leduc_F-2026-1215.png", "facture"),
    (DOSSIER_JEU_DE_TEST / "T04_Moulin_MV-2026-0431.png", "facture"),
    (DOSSIER_JEU_DE_TEST / "T05_Leduc_F-2026-1228.png", "facture"),
    (DOSSIER_JEU_DE_TEST / "T07_Moulin_MV-2026-0450.png", "facture"),
    (DOSSIER_JEU_DE_TEST / "T08_Leduc_F-2026-1240.png", "facture"),
    (DOSSIER_JEU_DE_TEST / "T09_Leduc_F-2026-1252_photo-floue.png", "facture"),
    (DOSSIER_JEU_DE_TEST / "T10_Moulin_MV-2026-0466.png", "facture"),
    (DOSSIER_TARIFS_PDF / "M1_Mercuriale_Cash-Pro-Nord.pdf", "devis"),
    (DOSSIER_TARIFS_PDF / "M2_Mercuriale_Minoterie-Dupré.pdf", "devis"),
]
# T06 (doublon de T05) et M2bis (doublon de M2) sont volontairement exclus :
# leur bon comportement est d'être bloqués par le code (numéro déjà vu), pas
# une question de qualité de lecture par le modèle.


def convertir_pdf_en_png(chemin_pdf: Path) -> Path:
    """Convertit la première page d'un PDF en PNG, pour que Groq/Mistral
    puissent le lire (ils n'acceptent que des images, pas des PDF)."""
    import pymupdf

    DOSSIER_IMAGES_CONVERTIES.mkdir(parents=True, exist_ok=True)
    chemin_png = DOSSIER_IMAGES_CONVERTIES / (chemin_pdf.stem + ".png")
    if not chemin_png.exists():
        doc = pymupdf.open(chemin_pdf)
        page = doc[0]
        page.get_pixmap(dpi=200).save(chemin_png)
    return chemin_png


def parser_prix_attendu(texte: str):
    """"8,20 €/kg" -> 8.20. "— (...)" -> None (pas de prix direct attendu)."""
    if not texte or texte.strip().startswith("—"):
        return None
    m = re.search(r"([\d,]+)\s*€", texte)
    return float(m.group(1).replace(",", ".")) if m else None


def parser_doute_attendu(texte: str) -> bool:
    return str(texte).strip().lower().startswith("oui")


def charger_verite_terrain():
    lignes = pd.read_excel(VERITE_TERRAIN, sheet_name="Lignes attendues")
    par_fichier = {}
    for _, ligne in lignes.iterrows():
        par_fichier.setdefault(ligne["Fichier"], []).append(ligne)
    return par_fichier


def éléments_correspondants(extraction: dict) -> list[dict]:
    """Les lignes du JSON renvoyé par le modèle, ou liste vide si absent/invalide."""
    if not extraction or not isinstance(extraction.get("lignes"), list):
        return []
    return extraction["lignes"]


def évaluer_document(agent: Agent, chemin: Path, type_document: str, lignes_attendues: list) -> dict:
    prompt = agent.lire_prompt("lecture_document.txt")
    résultat = agent.lire_document(str(chemin), prompt)
    extraction = résultat["extraction"]
    lignes_lues = éléments_correspondants(extraction)

    lignes_notées = 0
    lignes_prix_juste = 0
    lignes_doute_juste = 0
    for i, attendue in enumerate(lignes_attendues):
        if i >= len(lignes_lues):
            continue  # ligne manquante : comptée comme notée mais fausse (pas de +1)
        lignes_notées += 1
        normalisée = normaliser_ligne(lignes_lues[i], type_document)
        prix_attendu = parser_prix_attendu(attendue["Prix attendu"])
        if prix_attendu is None:
            # Pas de prix direct attendu (ex. contenance absente à la source) :
            # la bonne réponse est "à vérifier", pas un prix inventé.
            if normalisée["doute"]:
                lignes_prix_juste += 1
        elif normalisée["prix_par_unite_base"] is not None and abs(normalisée["prix_par_unite_base"] - prix_attendu) < 0.01:
            lignes_prix_juste += 1

        doute_attendu = parser_doute_attendu(attendue["« À vérifier » attendu ?"])
        if normalisée["doute"] == doute_attendu:
            lignes_doute_juste += 1

    return {
        "json_valide": extraction is not None,
        "latence_s": résultat["latence_s"],
        "erreur": résultat["erreur"],
        "nb_lignes_attendues": len(lignes_attendues),
        "nb_lignes_lues": len(lignes_lues),
        "lignes_notées": lignes_notées,
        "lignes_prix_juste": lignes_prix_juste,
        "lignes_doute_juste": lignes_doute_juste,
    }


def construire_agents() -> dict[str, Agent]:
    """Construit les agents réellement testables.

    Groq et Mistral sont exclus du test en direct (pas une erreur de code) :
    - Groq : plus aucun modèle de la liste (/v1/models) n'accepte d'image,
      le dernier modèle de vision (llama-3.2-90b-vision-preview) est
      décommissionné. Vérifié aussi en direct : le modèle restant
      (openai/gpt-oss-120b) rejette tout contenu non textuel.
    - Mistral : le compte renvoie 402 "billing_no_api_budget_configured"
      même sur un simple message texte sans image — il faut une carte
      bancaire enregistrée pour activer l'API, contrairement à Gemini et
      Groq. Décision du 17/12 : documenter cette limite plutôt que
      d'ajouter une carte, voir docs/BENCHMARK_IA.md.
    """
    agents = {}
    if os.getenv("GEMINI_API_KEY"):
        agents["Gemini"] = AgentGemini(os.getenv("GEMINI_API_KEY"))
    return agents


def main():
    agents = construire_agents()
    if not agents:
        print("Aucune clé API trouvée dans .env (GEMINI_API_KEY, GROQ_API_KEY, MISTRAL_API_KEY).")
        return

    verite_terrain = charger_verite_terrain()
    résultats = {nom: [] for nom in agents}

    for chemin, type_document in DOCUMENTS_TEST:
        chemin_à_lire = chemin
        if chemin.suffix.lower() == ".pdf":
            chemin_à_lire = convertir_pdf_en_png(chemin)
        lignes_attendues = verite_terrain.get(chemin.name, [])

        for nom, agent in agents.items():
            print(f"[{nom}] {chemin.name}...")
            r = évaluer_document(agent, chemin_à_lire, type_document, lignes_attendues)
            r["fichier"] = chemin.name
            résultats[nom].append(r)

    for nom, lignes in résultats.items():
        total_notées = sum(r["lignes_notées"] for r in lignes)
        total_prix_juste = sum(r["lignes_prix_juste"] for r in lignes)
        total_doute_juste = sum(r["lignes_doute_juste"] for r in lignes)
        json_valides = sum(r["json_valide"] for r in lignes)
        latence_moy = sum(r["latence_s"] for r in lignes) / len(lignes)
        print(f"\n=== {nom} ===")
        print(f"JSON valide : {json_valides}/{len(lignes)} documents")
        print(f"Prix au kg/L justes : {total_prix_juste}/{total_notées} lignes "
              f"({100 * total_prix_juste / total_notées:.1f}%)" if total_notées else "Prix au kg/L : aucune ligne notée")
        print(f"Doute juste : {total_doute_juste}/{total_notées} lignes "
              f"({100 * total_doute_juste / total_notées:.1f}%)" if total_notées else "")
        print(f"Latence moyenne : {latence_moy:.2f}s")
        erreurs = [r for r in lignes if r["erreur"]]
        if erreurs:
            print(f"Erreurs ({len(erreurs)}) :")
            for r in erreurs:
                print(f"  - {r['fichier']}: {r['erreur']}")


if __name__ == "__main__":
    main()
