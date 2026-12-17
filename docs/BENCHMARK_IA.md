# Benchmark des modèles d'IA pour la lecture de documents (ticket #23)

*Audrey, 17/12/2026. Reviewer : Melvyn (c'est lui qui utilisera le modèle choisi
pour #18, l'agent de lecture).*

## Méthode

Code : `backend/agents/` (classe mère `Agent` + un agent par fournisseur,
règles de Hakim respectées : prompt séparé dans `backend/prompts/`, réponse en
JSON, température à 0). Script de test : `data/scripts/benchmark_ia.py`.

Jeu de test : les 11 documents du dépôt des CMO (10 photos de factures + 1
tarif PDF ayant servi au test, Kevin a donné son accord), notés contre leur
vérité terrain officielle (`jeu-de-test/Verite_terrain_et_resultats.xlsx`,
utilisé en local uniquement — il contient une ancienne clé désactivée, jamais
commité dans notre dépôt).

Chaque modèle ne fait QUE lire (libellé, quantité, prix unitaire HT, montant,
contenance) : le prix au kilo/litre est calculé par `backend/calculs.py`
(`normaliser_ligne`, déjà écrit par Aïssatou pour #20), jamais par l'IA — règle
des CMO respectée aussi dans ce benchmark.

## Résultat : seul Gemini a pu être testé en conditions réelles

| | Gemini | Groq | Mistral |
|---|---|---|---|
| **Testable gratuitement, sans carte bancaire** | Oui | Oui | **Non** |
| **Modèle de vision disponible** | Oui (`gemini-3.8-flash`) | **Non** | Oui (`mistral-small-latest`), mais inaccessible |
| **Documents lus avec succès** | 8/11 | 0/11 | 0/11 |
| **JSON valide** | 8/8 (100 %) | — | — |
| **Prix au kg/L justes au centime** | 24/24 lignes (**100 %**) | — | — |
| **Lignes « à vérifier » correctement signalées** | 21/24 (**87,5 %**) | — | — |
| **Latence moyenne** | 42,9 s / document | — | — |
| **Limite gratuite rencontrée** | **20 requêtes/jour** (quota atteint pendant le test) | Modèle de vision décommissionné (voir ci-dessous) | Carte bancaire exigée pour toute requête, même sans image (402 `billing_no_api_budget_configured`) |
| **Pays de traitement** | États-Unis (API Gemini standard, pas Vertex AI région Europe) | États-Unis (documentation Groq) | Europe (entreprise française, à confirmer précisément) |

**Groq et Mistral n'ont pas pu être comparés en conditions réelles**, pour des
raisons vérifiées en direct, pas des suppositions :

- **Groq** : la liste des modèles disponibles (`/v1/models`) ne contient plus
  aucun modèle de vision. Le modèle utilisé par Hakim dans son cours
  (`llama-3.2-90b-vision-preview`) est décommissionné (erreur explicite de
  l'API). Testé avec le modèle restant le plus proche (`openai/gpt-oss-120b`) :
  il refuse tout contenu autre que du texte (`content must be a string`).
- **Mistral** : plus de modèle "pixtral" dans la liste des modèles. Testé avec
  `mistral-small-latest` (chat classique, image en entrée) : erreur 402 "vous
  avez besoin d'un abonnement". **Même un message texte seul, sans image,
  renvoie la même erreur** : ce n'est donc pas une limite liée à la vision,
  mais à l'absence de carte bancaire enregistrée sur le compte — une
  contrainte que Gemini et Groq n'ont pas.

## Détail des résultats Gemini

- **Précision des prix** : 24 lignes notées sur les 8 documents lus, **24
  justes au centime près** (100 %) — aucun écart avec la vérité terrain.
- **Lignes "à vérifier"** : 21/24 correctement signalées (87,5 %). C'est
  **sous le seuil de 90 %** que le jeu de test des CMO fixe comme objectif
  ("Erreurs signalées"). Le détail ligne par ligne des 3 écarts n'a pas pu
  être conservé (le quota journalier a été atteint juste après ce run, voir
  plus bas) — à reprendre dans un futur test pour comprendre si c'est
  systématique (ex. un type de contenance en particulier) ou ponctuel.
- **3 documents non lus par quota, pas par erreur de lecture** : le niveau
  gratuit de Gemini limite à **20 requêtes par jour** par modèle
  (`gemini-3.8-flash`). Avec les tentatives de relance automatiques (3 essais
  par document en cas d'erreur temporaire), le quota du jour a été consommé
  avant la fin des 11 documents. **Ce chiffre de 20/jour correspond exactement
  à ce que la démo des CMO en n8n avait déjà identifié** (partie 4 du contexte
  MD5), ce qui confirme que ce n'est pas spécifique à notre compte.

## Choix retenu

**Gemini (`gemini-3.8-flash`)**, par défaut : c'est le seul des trois modèles
testables sans ajouter de carte bancaire, et le seul qui a effectivement un
modèle de vision disponible aujourd'hui. Les résultats sont bons sur la partie
la plus critique (prix au kg/L, 100 %), avec une réserve sur le taux de
signalement des doutes (87,5 %, sous le seuil visé de 90 %) à surveiller une
fois en usage réel.

**Point d'attention pour #18 (Melvyn) et #24 (Jane, document RGPD)** :

1. **Le quota de 20 requêtes/jour est une vraie contrainte pour la démo** du
   vendredi — prévoir soit une clé Gemini dédiée au jour du jury, soit un
   compte avec facturation activée (le niveau payant lève cette limite sans
   forcément engendrer de coût réel si l'usage reste faible).
2. **Les données partent aux États-Unis** avec l'API Gemini standard (pas de
   région Europe sans passer par Vertex AI, plus complexe à mettre en place).
   À documenter honnêtement dans le DPA (#24), comme le Cloud Act déjà noté
   pour Supabase (section 12.2 du contexte MD5).
3. **Mistral reste la meilleure option RGPD sur le papier** (entreprise
   française) mais n'a pas pu être testé faute de carte bancaire sur le
   compte. Si le projet continue après vendredi, vaut le coup de refaire ce
   test avec une carte enregistrée.

## Regénérer ce benchmark

```bash
source .venv/bin/activate
python data/scripts/benchmark_ia.py
```

Nécessite `GEMINI_API_KEY` dans `.env` (Groq et Mistral exclus du script tant
que les limites ci-dessus ne sont pas levées, voir le commentaire dans
`construire_agents()`). Les documents de test et la vérité terrain vont dans
`data/raw/jeu-de-test/` et `data/raw/documents_test_CMO/` (non commités,
voir .gitignore) — à redemander à Jane si besoin de les régénérer.
