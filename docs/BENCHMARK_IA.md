# Benchmark des modèles d'IA pour la lecture de documents (ticket #23)

*Audrey, 17/12/2026. Reviewer : Melvyn (#18, l'agent de lecture réel).*

## Méthode

Architecture commune avec Melvyn (branche `feat/agent-lecture`, #18), pour
comparer les 3 fournisseurs avec exactement le même prompt et le même code de
contrôle :
- `backend/agents/agent.py` : classe mère `Agent` + interface `ClientIA`
  (Melvyn).
- `backend/agents/agent_lecture.py` : `AgentLecture`, l'agent réel de lecture
  (Melvyn).
- `backend/agents/client_gemini.py`, `client_groq.py`, `client_mistral.py` :
  un client par fournisseur (ce ticket), chacun implémente seulement
  `envoyer()` — l'appel réseau, rien d'autre.
- `backend/prompts/lecture_systeme.txt`, `lecture_document.txt` : prompt
  unique repris du workflow n8n des CMO (Melvyn).

Jeu de test : les 11 documents du dépôt des CMO (10 photos + 1 tarif PDF),
notés contre leur vérité terrain officielle
(`jeu-de-test/Verite_terrain_et_resultats.xlsx`, utilisé en local uniquement
— ancienne clé désactivée à l'intérieur, jamais commité). Les mêmes documents
existent aussi, renommés, dans `reference/documents-test/` (#11, déjà fusionné
dans `dev`) : on garde les noms d'origine côté benchmark pour rester aligné
avec le tableur de vérité terrain sans refaire la correspondance.

L'IA ne fait que lire (libellé, quantité, prix unitaire HT, montant,
contenance, type de document) : le prix au kilo/litre est calculé par
`backend/calculs.py` (`normaliser_document`/`normaliser_ligne`, #20), jamais
par le modèle.

## Tableau des résultats

| | Gemini | Groq | Mistral |
|---|---|---|---|
| **Modèle de vision disponible aujourd'hui** | Oui (`gemini-3.8-flash`) | **Non** | Oui en théorie (`mistral-small-latest`), mais inaccessible |
| **Testable sans carte bancaire** | Oui | Oui | **Non** |
| **Gratuit autorisé pour un usage européen** | **Non** — conditions Gemini (23/03/2026), section "Use Restrictions" : le gratuit est interdit en UE/Suisse/UK, seule l'offre payante est permise | Pas de restriction équivalente trouvée dans leur contrat | Oui (société française) |
| **Entraînement sur nos données** | Non par défaut ; conditions renforcées en UE ("How Google uses Your Data" des Paid Services s'applique aussi au gratuit) | Non, explicitement exclu du contrat (section 4.2, sauf accord contraire) | **Oui par défaut**, désactivable (Admin > Privacy > "Anonymous improvement data") |
| **Pays de traitement** | États-Unis (API standard, pas de région Europe sans Vertex AI) | États-Unis (stockage sur Google Cloud, logs jusqu'à 30 jours) | Europe (à confirmer précisément : hébergement et durée non trouvés) |
| **Transfert UE→US couvert légalement** | Oui, Google certifié Data Privacy Framework UE-US | Non certifié ; clauses contractuelles "approuvées" mais qui ne couvrent pas les données envoyées à l'API | Non concerné (société française) |
| **Documents lus avec succès (sur 11)** | 8/11 (3 bloqués par quota, pas par erreur de lecture) | 0/11 | 0/11 |
| **JSON valide** | 8/8 (100 %) | — | — |
| **Prix au kg/L justes au centime** | 24/24 lignes (**100 %**) | — | — |
| **Lignes "à vérifier" bien signalées** | 21/24 (**87,5 %**, sous le seuil de 90 % visé par les CMO) | — | — |
| **Latence moyenne** | 42,9 s / document | — | — |
| **Limite gratuite constatée** | **20 requêtes/jour** par modèle (quota atteint en conditions réelles) | Aucun modèle vision utilisable, limite non pertinente | Carte bancaire exigée avant tout accès (402 `billing_no_api_budget_configured`, même sur un texte seul sans image) |

**Note sur les chiffres Gemini** : mesurés avec une version antérieure du
prompt côté MD5 (très proche de celle de Melvyn, mêmes champs de sortie,
avant qu'on unifie l'architecture le 17/12). Un nouveau run avec l'agent
unifié (`AgentLecture` + `ClientGemini`) a été tenté le même jour, mais l'API
Gemini renvoyait des erreurs 503 "forte demande" sur 3 modèles testés
(`gemini-3.8-flash`, `gemini-2.5-flash` — devenu indisponible pour les
nouveaux comptes entre-temps —, `gemini-3.5-flash-lite`), indépendamment de
notre code. **À reconfirmer avec l'agent unifié dès que l'API est stable** ;
les deux prompts étant très proches (mêmes champs, mêmes règles de lecture),
l'écart attendu est faible.

## Pourquoi Groq et Mistral n'ont pas pu être testés en direct

- **Groq** : la liste des modèles disponibles (`/v1/models`) ne contient plus
  de modèle de vision stable. Le modèle utilisé par Hakim en cours
  (`llama-3.2-90b-vision-preview`, puis Llama 4 Scout) est décommissionné
  (17/07/2026). Le seul modèle vision restant (`qwen/qwen3.8-27b`) est en
  statut "Preview", que Groq déconseille en production. Testé en direct avec
  le modèle le plus proche accessible (`openai/gpt-oss-120b`) : il refuse
  tout contenu non textuel (`content must be a string`).
- **Mistral** : plus de modèle "Pixtral" ni `mistral-small-2506`/
  `mistral-medium-2508` dans la liste des modèles — retirés. Testé avec
  `mistral-small-latest` (chat avec image) : erreur 402 "vous avez besoin
  d'un abonnement". **Même un message texte seul, sans image, renvoie la
  même erreur** : ce n'est donc pas une limite de vision, mais l'absence de
  carte bancaire enregistrée sur le compte — une contrainte que Gemini et
  Groq n'ont pas. À noter aussi : les PDF ne passent pas par le chat Mistral,
  il faudrait leur endpoint OCR dédié (`/v1/ocr`, `mistral-ocr-latest`, forme
  de réponse différente, non implémenté ici faute de temps).

## RGPD et AI Act (pour le #24, résumé des recherches de Melvyn)

- Une facture contient parfois des données personnelles (nom d'un artisan en
  entreprise individuelle, d'un livreur) : le RGPD s'applique, même si le
  contenu est surtout des données d'entreprise.
- **Transfert vers les États-Unis** (Gemini et Groq) : Google est certifié
  Data Privacy Framework UE-US (vérifiable sur
  dataprivacyframework.gov/list) ; Groq ne l'est pas et ses clauses
  contractuelles ne couvrent pas explicitement les données envoyées à l'API.
- **Mistral simplifie ce point** (société française) à condition de
  désactiver l'entraînement sur les données dans le panneau Admin.
- **AI Act** : lire des factures et préparer un message de négociation est un
  usage à "risque minimal" (pas dans la liste des usages à haut risque). Deux
  obligations s'appliquent quand même : la culture de l'IA (applicable
  depuis février 2025) et la transparence (applicable depuis août 2026) — le
  boulanger doit savoir qu'une IA a lu son document, et valider avant tout
  enregistrement (déjà le cas, écrans Valider/Décision).

## Choix retenu, revu après les points légaux de Melvyn

**Aucun des 3 modèles n'est un choix "gratuit, sans carte, légalement propre
pour l'UE" simple** :
- Gemini lit très bien (100 % des prix justes dans nos tests) mais son
  niveau gratuit est **interdit par ses propres conditions pour un usage en
  UE** — un vrai risque si on le présente comme "gratuit" dans le rendu.
- Groq n'a tout simplement plus de modèle de vision utilisable aujourd'hui.
- Mistral est le plus propre juridiquement (société française, opt-out de
  l'entraînement) mais exige une carte bancaire, même si l'usage reste dans
  les limites gratuites une fois la carte ajoutée.

**Recommandation pour vendredi** : garder **Gemini** pour la démo technique
(c'est le seul qui marche réellement aujourd'hui, et le niveau gratuit reste
utilisable techniquement, seules ses CGU l'interdisent), **mais l'écrire
honnêtement dans le document RGPD (#24)** : le produit utilise actuellement
un niveau gratuit non conforme aux CGU Gemini pour un usage européen, à
corriger avant toute mise en production réelle (passer à l'offre payante
Gemini, ou basculer sur Mistral avec facturation activée). Ne pas présenter
Gemini comme "la solution gratuite retenue" dans le rendu DevPost sans cette
réserve.

## Après le hackathon : passage en production (clients payants)

Question posée par Audrey le 17/12, hors périmètre du rendu de vendredi mais
à garder pour la suite du projet.

Le choix ci-dessus est contraint par la règle du hackathon ("gratuit à
l'usage"). **Cette contrainte disparaît dès que Mercuriale facture de vrais
clients** : la question n'est plus "lequel est gratuit", mais "lequel est le
plus fiable et le plus défendable sur le RGPD", et l'architecture `ClientIA`
(Melvyn) rend le changement de fournisseur peu coûteux en code — un réglage
dans le `.env`, pas une réécriture.

**Proposition : tester Gemini et Mistral en conditions payantes avant de
trancher**, plutôt que de décider à l'aveugle :

- **Gemini payant** : option la plus sûre à court terme. On a déjà la preuve
  que la lecture est bonne (100 % des prix justes sur ce jeu de test). Passer
  au payant supprime à la fois le problème des CGU en UE et la limite de 20
  requêtes/jour. Limite : les données continuent de partir aux États-Unis,
  un point de friction RGPD qui existe déjà ailleurs dans le projet (Cloud
  Act, Supabase).
- **Mistral payant** : l'argument commercial RGPD le plus fort pour vendre à
  des boulangers français (société française, pas de transfert hors UE,
  opt-out d'entraînement). **Sa qualité de lecture n'a encore jamais été
  mesurée** : bloqué jusqu'ici par l'absence de carte bancaire sur le compte
  de test. À ajouter réellement au benchmark (coût minime) avant de le
  recommander, pas seulement sur dossier.
- **Groq** : écarté pour l'instant, pas une question de prix mais de
  capacité : aucun modèle de vision stable disponible aujourd'hui. À
  resurveiller si Groq relance une offre de vision en production.

## Regénérer ce benchmark

```bash
source .venv/bin/activate
pip install -r backend/requirements-benchmark.txt
python data/scripts/benchmark_ia.py
```

Nécessite `GEMINI_API_KEY` dans `.env` (Groq et Mistral exclus du script tant
que les limites ci-dessus ne sont pas levées, voir `construire_clients()`).
Les dépendances propres au benchmark (groq, mistralai, pandas, openpyxl,
pymupdf) sont dans `backend/requirements-benchmark.txt`, séparées de
`backend/requirements.txt` : Render ne les installe pas pour le produit
déployé, qui n'utilise que Gemini (remarque de Melvyn sur la revue du #23).
