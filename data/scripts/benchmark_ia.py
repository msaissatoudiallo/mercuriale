"""Benchmark Gemini / Groq / Mistral pour la lecture de documents (ticket #23).

Utilise l'agent commun de Melvyn (backend/agents/agent_lecture.py, #18) : même
prompt, même code de contrôle, pour les 3 fournisseurs — seul le « client »
change (backend/agents/client_<fournisseur>.py). Les lignes lues sont
calculées par backend/calculs.py (normaliser_document), jamais par l'IA.

Jeu de test et vérité terrain : data/raw/jeu-de-test/ (téléchargés depuis le
dépôt des CMO, accord de Kevin, non commités — voir data/raw/ dans
.gitignore). Les mêmes documents existent aussi, renommés, dans
reference/documents-test/ (ticket #11) : on garde ici les noms d'origine
(T01, M1...) pour rester alignés avec le tableur de vérité terrain sans
avoir à retrouver quelle photo renommée correspond à quelle ligne.

Dépendances : backend/requirements-benchmark.txt (groq, mistralai, pandas,
openpyxl, pymupdf) — séparées de backend/requirements.txt pour que Render
n'installe pas ce qui ne sert pas au produit déployé (remarque de Melvyn).

Usage :
    source .venv/bin/activate
    pip install -r backend/requirements-benchmark.txt
    python data/scripts/benchmark_ia.py
"""

import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RACINE / "backend"))

from agents.agent import ClientIA  # noqa: E402
from agents.agent_lecture import AgentLecture  # noqa: E402
from calculs import normaliser_document  # noqa: E402

load_dotenv(RACINE / ".env")

DOSSIER_JEU_DE_TEST = RACINE / "data" / "raw" / "jeu-de-test"
DOSSIER_TARIFS_PDF = RACINE / "data" / "raw" / "documents_test_CMO"
VERITE_TERRAIN = DOSSIER_JEU_DE_TEST / "Verite_terrain_et_resultats.xlsx"
DOSSIER_IMAGES_CONVERTIES = RACINE / "data" / "raw" / "tarifs_convertis_png"

# (fichier, type annoncé par le boulanger au Scanner)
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
# T06 (doublon de T05) et M2bis (doublon de M2) exclus : leur bon
# comportement est d'être bloqués par le code (numéro déjà vu), pas une
# question de qualité de lecture par le modèle.


def convertir_pdf_en_png(chemin_pdf: Path) -> Path:
    """Convertit la 1re page d'un PDF en PNG (Groq/Mistral ne lisent pas les PDF)."""
    import pymupdf

    DOSSIER_IMAGES_CONVERTIES.mkdir(parents=True, exist_ok=True)
    chemin_png = DOSSIER_IMAGES_CONVERTIES / (chemin_pdf.stem + ".png")
    if not chemin_png.exists():
        pymupdf.open(chemin_pdf)[0].get_pixmap(dpi=200).save(chemin_png)
    return chemin_png


def parser_prix_attendu(texte: str):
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


def évaluer_document(agent: AgentLecture, chemin: Path, type_annonce: str,
                      type_mime: str, lignes_attendues: list) -> dict:
    début = time.monotonic()
    erreur = None
    normalisé = None
    try:
        résultat = agent.lire(chemin.read_bytes(), type_annonce)
        normalisé = normaliser_document(résultat["extraction"], type_annonce)
    except Exception as exc:  # on veut mesurer tous les échecs, y compris réseau
        erreur = f"{type(exc).__name__}: {exc}"
    latence_s = time.monotonic() - début

    lignes_lues = normalisé["lignes"] if normalisé else []
    lignes_notées = lignes_prix_juste = lignes_doute_juste = 0
    for i, attendue in enumerate(lignes_attendues):
        if i >= len(lignes_lues):
            continue
        lignes_notées += 1
        ligne = lignes_lues[i]
        prix_attendu = parser_prix_attendu(attendue["Prix attendu"])
        if prix_attendu is None:
            if ligne["doute"]:
                lignes_prix_juste += 1
        elif ligne["prix_par_unite_base"] is not None and abs(ligne["prix_par_unite_base"] - prix_attendu) < 0.01:
            lignes_prix_juste += 1

        doute_attendu = parser_doute_attendu(attendue["« À vérifier » attendu ?"])
        if ligne["doute"] == doute_attendu:
            lignes_doute_juste += 1

    return {
        "fichier": chemin.name,
        "json_valide": normalisé is not None,
        "latence_s": round(latence_s, 2),
        "erreur": erreur,
        "nb_lignes_attendues": len(lignes_attendues),
        "nb_lignes_lues": len(lignes_lues),
        "lignes_notées": lignes_notées,
        "lignes_prix_juste": lignes_prix_juste,
        "lignes_doute_juste": lignes_doute_juste,
    }


def construire_clients() -> dict[str, ClientIA]:
    """Construit les clients réellement testables.

    Groq et Mistral sont exclus du test en direct (pas une erreur de code,
    voir backend/agents/client_groq.py et client_mistral.py pour le détail
    vérifié) : Groq n'a plus de modèle de vision stable, Mistral exige une
    carte bancaire (402 même sans image). Décision du 17/12 : les documenter
    sans les tester en direct plutôt que lever ces blocages.
    """
    clients = {}
    if os.getenv("GEMINI_API_KEY"):
        from agents.client_gemini import ClientGemini
        clients["Gemini"] = ClientGemini(os.getenv("GEMINI_API_KEY"))
    return clients


def main():
    clients = construire_clients()
    if not clients:
        print("Aucun client testable (voir GEMINI_API_KEY dans .env).")
        return

    verite_terrain = charger_verite_terrain()
    résultats = {nom: [] for nom in clients}

    for chemin, type_annonce in DOCUMENTS_TEST:
        chemin_à_lire = chemin
        if chemin.suffix.lower() == ".pdf":
            chemin_à_lire = convertir_pdf_en_png(chemin)
        lignes_attendues = verite_terrain.get(chemin.name, [])
        type_mime = "image/png"

        for nom, client in clients.items():
            print(f"[{nom}] {chemin.name}...")
            agent = AgentLecture(client)
            résultats[nom].append(évaluer_document(agent, chemin_à_lire, type_annonce, type_mime, lignes_attendues))

    for nom, lignes in résultats.items():
        total_notées = sum(r["lignes_notées"] for r in lignes)
        total_prix_juste = sum(r["lignes_prix_juste"] for r in lignes)
        total_doute_juste = sum(r["lignes_doute_juste"] for r in lignes)
        json_valides = sum(r["json_valide"] for r in lignes)
        latence_moy = sum(r["latence_s"] for r in lignes) / len(lignes)
        print(f"\n=== {nom} ===")
        print(f"JSON valide : {json_valides}/{len(lignes)} documents")
        if total_notées:
            print(f"Prix au kg/L justes : {total_prix_juste}/{total_notées} lignes "
                  f"({100 * total_prix_juste / total_notées:.1f}%)")
            print(f"Doute juste : {total_doute_juste}/{total_notées} lignes "
                  f"({100 * total_doute_juste / total_notées:.1f}%)")
        print(f"Latence moyenne : {latence_moy:.2f}s")
        erreurs = [r for r in lignes if r["erreur"]]
        if erreurs:
            print(f"Erreurs ({len(erreurs)}) :")
            for r in erreurs:
                print(f"  - {r['fichier']}: {r['erreur']}")


if __name__ == "__main__":
    main()
