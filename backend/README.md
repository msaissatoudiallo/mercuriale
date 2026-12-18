# Backend

API en Python avec FastAPI : réception des documents, lecture par l'IA, calculs des prix au kilo, alertes.

État actuel : squelette qui démarre (route `/health`). Le reste arrive avec les prochains tickets.

## Fichiers

| Fichier | Rôle |
|---|---|
| `main.py` | L'application FastAPI et la route `GET /health` |
| `routes_documents.py` | Les routes de l'import des documents (#19) : un tunnel facture et un tunnel devis, le suivi de la lecture, le type, la validation |
| `documents.py` | Les règles de l'import (#19) : lecture en arrière-plan avec relances si l'IA est saturée, doublons, changement de type sans relecture, validation qui enregistre les prix puis crée les alertes, lectures interrompues par un redémarrage |
| `routes_alertes.py` | Les routes `GET /alertes` et `POST /decisions` (#31) |
| `alertes.py` | Les règles des alertes et des décisions (#31). `creer_alertes()` est à appeler après la validation d'une facture (#19) |
| `marche.py` | Le marché français (#64) : les indices de prix publics de l'INSEE (sans clé), gardés une journée en mémoire ; prix « au rythme du marché ». Si l'INSEE ne répond pas, les écrans cachent ce bloc |
| `routes_historique.py` | La route `GET /historique` (#67) : les factures et devis validés |
| `historique.py` | L'historique des documents validés (#67) : les 100 derniers, avec ce qui a été lu (les photos ne sont pas gardées) |
| `base_donnees.py` | Les appels à la base Supabase (#31) : lire, ajouter, modifier |
| `agents/agent_redaction.py` | `AgentRedaction` (#31) : textes des alertes et message de négociation. Le code vérifie chaque chiffre et garde un modèle de secours |
| `config.py` | Lecture des variables d'environnement (aucune clé dans le code) |
| `requirements.txt` | Les dépendances, avec leurs versions figées |
| `requirements-benchmark.txt` | Dépendances du benchmark seulement (#23), non installées sur Render |
| `calculs.py` | Les calculs des prix, repris du workflow des CMO (#20) : l'IA ne calcule jamais |
| `agents/agent.py` | Classe mère `Agent` (#18) : température 0, réponse JSON vérifiée, deuxième essai, prompts lus dans `prompts/`. Interface `ClientIA`, que chaque fournisseur d'IA implémente |
| `agents/agent_lecture.py` | `AgentLecture` (#18) : lit une facture ou un devis, dit si le document est du bon type |
| `agents/client_gemini.py`, `client_groq.py`, `client_mistral.py` | Un client par fournisseur d'IA, écrits pour le benchmark (#23). Seul Gemini est utilisé |
| `agents/choix_client.py` | Crée le client choisi dans le `.env` (`IA_FOURNISSEUR`, `IA_MODELE`) et vérifie sa clé (#18) |
| `essai_lecture.py` | Essai réel de la lecture sur un document, avec une vraie clé (#18) |
| `prompts/` | Les prompts, en fichiers texte, jamais dans le code (voir `prompts/README.md`) |
| `sql/creer_la_base.sql` | Création de la base Supabase (#22) |
| `tests/` | Tests automatiques : `python -m unittest discover tests` |

## Lancer le serveur en local

À faire une seule fois, depuis le dossier `backend/` :

```bash
python -m venv .venv
./.venv/Scripts/python -m pip install -r requirements.txt
```

Sous macOS ou Linux, remplacer `./.venv/Scripts/python` par `./.venv/bin/python`.

Le fichier `.env` est facultatif pour l'instant (une valeur par défaut existe). Pour le créer, copier le modèle qui est à la racine du dépôt :

```bash
cp ../.env.example ../.env
```

Le `.env` n'est jamais envoyé sur GitHub : ne jamais y mettre de clé ailleurs que dans ce fichier.

Démarrer le serveur :

```bash
./.venv/Scripts/python -m uvicorn main:app --reload --port 8000
```

Arrêter le serveur : `Ctrl + C`.

## Vérifier que ça marche

| Adresse | Résultat attendu |
|---|---|
| http://localhost:8000/prix | le dernier prix payé de chaque produit, pour l'écran Mes prix (il faut aussi la base réglée) |
| http://localhost:8000/health | `{"status":"ok"}` |
| http://localhost:8000/docs | la documentation automatique « Mercuriale API » |
| http://localhost:8000/documents | les documents en attente (il faut aussi `SUPABASE_URL` et `SUPABASE_KEY`) |
| http://localhost:8000/alertes | les alertes à décider (il faut `SUPABASE_URL` et `SUPABASE_KEY`, sinon « pas encore réglée ») |

## Variables d'environnement

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `FRONTEND_URL` | Adresse(s) des écrans autorisées à appeler l'API (CORS, ticket #8). Plusieurs adresses possibles, séparées par des virgules, sans barre finale. Exemple en ligne : `https://mercuriale.onrender.com` | `http://localhost:5173` |
| `IA_FOURNISSEUR` | IA de lecture des documents (#18) : `gemini`, `groq` ou `mistral` | `gemini` (choix du benchmark, #23) |
| `IA_MODELE` | Modèle de l'IA. Vide : le client garde le sien | vide (`gemini-3.6-flash`) |
| `IA_MODELES_SECOURS` | Modèles essayés si le principal est saturé (erreur 503) ou limité (erreur 429), séparés par des virgules. Vide : aucun secours | absente (`gemini-3.8-flash`) |
| `IA_RESOLUTION_IMAGE` | Résolution de l'image envoyée à Gemini : `low`, `medium` ou `high`. Moins de détails peut accélérer la lecture, mais un chiffre peut être mal lu | vide (choix de Google) |
| `GEMINI_API_KEY` | Clé Gemini, **secrète** : uniquement dans le `.env` ou dans les variables de Render | aucune |
| `SUPABASE_URL` | Adresse du projet Supabase (« Project URL ») : alertes et décisions (#31) | aucune |
| `SUPABASE_KEY` | Clé **secrète** du serveur (`sb_secret_...`, ou l'ancienne `service_role`) : uniquement dans le `.env` ou dans les variables de Render | aucune |

Si une adresse manque dans `FRONTEND_URL`, le navigateur refuse la réponse du serveur : les écrans affichent alors « Serveur injoignable », alors que `/health` marche quand on l'ouvre directement.

Attention : les conditions de Gemini interdisent le niveau gratuit pour des utilisateurs situés en UE (voir `docs/BENCHMARK_IA.md`).

## Essayer la lecture d'un document

Avec une clé dans le `.env`, depuis le dossier `backend/` :

```bash
python essai_lecture.py ../reference/documents-test/photo-facture-01.jpeg facture
```

Le script affiche ce que l'IA a lu et les prix au kilo **calculés par `calculs.py`**. Le niveau gratuit de Gemini est limité à environ 20 requêtes par jour (constaté au #23) : un document à la fois.

## Le parcours d'un document (#19)

| Étape | Route | Ce qui se passe |
|---|---|---|
| 1. Envoi | `POST /documents/facture` ou `POST /documents/devis` | La photo ou le PDF est envoyé tel quel (corps de la demande), avec `?fournisseur=` et `?nom_fichier=` facultatifs. Réponse immédiate `202` : `{"id", "etat": "lecture"}` |
| 2. Lecture | (en arrière-plan) | L'agent de lecture (#18) lit le document. Si l'IA est saturée (503) ou limitée (429 par minute), modèle de secours, puis nouvel essai après 30 s et 2 min. Le fichier n'est gardé qu'en mémoire, jamais enregistré. Si le serveur redémarre pendant la lecture, le document passe en `erreur` (« La lecture a été interrompue. Renvoyez le document. »), au démarrage ou après 10 minutes |
| 3. Suivi | `GET /documents/{id}` | `etat` : `lecture`, `a_valider`, `type_a_confirmer`, `doublon` ou `erreur` |
| 4. Type | `POST /documents/{id}/type` | Le boulanger confirme l'autre type : calculs refaits, **sans relire** le document |
| 5. Validation | `POST /documents/{id}/validation` | `{"reponse": "valider" ou "refuser", "corrections": [...], "date_document": ...}`. Seulement ici les prix sont enregistrés, puis les alertes créées (#31, factures seulement) avec les textes modèles, et le document passe `validee` en dernier : après une coupure, on peut revalider sans rien compter deux fois. Le boulanger n'attend pas l'IA : elle rédige ensuite en arrière-plan, et ses textes vérifiés remplacent les modèles |
