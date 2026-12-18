# Mercuriale

**L'agent lit. Le boulanger décide.**

Mercuriale surveille les prix des fournisseurs d'une boulangerie artisanale. Le boulanger envoie ses factures (photo ou PDF). L'agent les lit et ramène chaque prix au kilo ou au litre. Il le compare ensuite aux anciennes factures, aux autres fournisseurs et au marché français (INSEE). Quand un prix monte, il prévient le boulanger, chiffre ce que ça lui coûte par mois et lui prépare un message de négociation. La décision reste au boulanger.

| | |
|---|---|
| **Application en ligne** | https://mercuriale.onrender.com |
| **API (documentation automatique)** | https://mercuriale-api.onrender.com/docs |
| **Mode démo (données fictives)** | https://mercuriale.onrender.com/?demo=1 |

> Hébergement gratuit : après un moment sans visite, le serveur se met en veille. La première ouverture peut prendre jusqu'à une minute.

---

## Pour qui, et pourquoi

**L'utilisateur.** Un boulanger artisan indépendant. Exemple réel, interrogé par l'équipe CMO : une boulangerie de Versailles, beaucoup de passage, mais beaucoup de concurrence. Elle a 4 fournisseurs de matières premières, dont un moulin.

**Son besoin.** Acheter au juste prix. Ses factures arrivent surtout par mail, parfois par courrier. Le moulin facture chaque semaine, les autres chaque mois.

**Le problème.** Il est débordé. Pour savoir si un prix a monté, il faut retrouver l'ancienne facture, refaire le calcul au kilo, puis comparer avec les autres fournisseurs. Personne n'a le temps, donc les hausses passent sans qu'on les voie. Avec la concurrence, chaque euro compte.

**La solution.** Mercuriale fait ce travail à sa place, en général en quelques secondes par facture :
- il repère la hausse dès la facture suivante ;
- il dit si elle suit le marché ou non ;
- il prépare le message pour négocier.

**Ce que ça peut rapporter.** D'après la simulation du binôme data sur 2 ans, une petite boulangerie-pâtisserie économise environ **270 € par mois** en choisissant le bon fournisseur. En prenant le moins cher pour chaque produit, l'économie monte à environ **470 € par mois**, soit 4 à 6 % de ses achats. C'est un ordre de grandeur : les fournisseurs ne publient pas leurs prix (voir plus bas, « Le travail sur les données »).

## Ce que voit le boulanger

| Écran | À quoi il sert |
|---|---|
| **Scanner / Importer** | Envoyer une ou plusieurs factures ou tarifs (photo ou PDF) |
| **À valider** | Vérifier ce que l'agent a lu, ligne par ligne ; corriger si besoin ; valider |
| **Aujourd'hui** | Les hausses à décider, et ce qu'on peut gagner par mois |
| **Décision** | La hausse face au marché français, puis : négocier, changer de fournisseur ou garder |
| **Mes prix** | Le dernier prix payé de chaque produit, sa variation, le fournisseur moins cher, le marché |
| **Historique** | Les décisions, les factures et les devis validés, avec ce qui a été lu |

## Les 3 règles

1. **L'IA lit, le code calcule.** L'IA extrait le texte des factures ; tous les calculs (prix au kilo, hausses, économies) sont faits par du code testé.
2. **Le boulanger valide.** Rien n'entre dans ses prix sans sa validation.
3. **Rien n'est envoyé aux fournisseurs.** Le message de négociation est un brouillon : le boulanger l'envoie lui-même.

---

## Documentation technique : la chaîne du serveur

```mermaid
flowchart TD
    A["1 · Envoi<br/>photo ou PDF"] --> B["2 · Lecture par l'IA<br/>en arrière-plan"]
    B --> C["3 · Calculs<br/>prix au kilo, doutes, dates"]
    C --> D{"4 · Doublon ?"}
    D -- oui --> X["Refusé, avec le nom<br/>de la facture existante"]
    D -- non --> E["5 · Validation<br/>par le boulanger"]
    E --> F["6 · Prix enregistrés"]
    F --> G["7 · Alertes calculées<br/>par le code"]
    G --> H["8 · Textes rédigés par l'IA<br/>chiffres vérifiés"]
    M["INSEE<br/>marché français"] --> I
    G --> I["9 · Écrans : alertes, prix, historique"]
    I --> J["10 · Décision du boulanger"]
```

### Les étapes, et le code qui les fait

| Étape | Ce qui se passe | Où, dans `backend/` |
|---|---|---|
| **1. Envoi** | Le fichier est vérifié (photo ou PDF, taille maximum) puis le document est créé. Réponse immédiate : le boulanger n'attend pas la lecture. | `routes_documents.py` (`POST /documents/facture` ou `/devis`), `documents.verifier_fichier`, `documents.enregistrer_envoi` |
| **2. Lecture** | L'agent de lecture envoie l'image à l'IA (Gemini) avec une consigne écrite, et reçoit du JSON. Les réponses sont vérifiées et réessayées si besoin. Si l'IA est saturée, un modèle de secours prend le relais, puis de nouveaux essais suivent après 30 s et 2 min. Le fichier reste en mémoire, il n'est jamais enregistré. | `agents/agent_lecture.py`, `prompts/lecture_*.txt`, `agents/client_gemini.py`, `documents.lire_avec_relances` |
| **3. Calculs** | Le code ramène chaque ligne au kilo ou au litre (contenance, colis, remise de pied de facture). Il marque comme « à vérifier » ce qui est douteux : confiance faible, contenance introuvable, date de plus de 4 mois ou dans le futur, photo floue. | `calculs.normaliser_document`, `calculs.normaliser_ligne` |
| **4. Doublon** | Même fournisseur et même numéro qu'un document déjà validé ou en attente : refusé. Le message dit lequel et où le retrouver. | `calculs.trouver_doublon`, `documents.message_doublon` |
| **5. Validation** | Le boulanger corrige et valide. Une facture plus ancienne du même fournisseur doit être validée d'abord ; sinon la hausse entre les deux ne serait pas vue. Une date corrigée est enregistrée aussitôt, et cet ordre est recalculé. Le statut « validée » est écrit en dernier : après une coupure, on peut revalider sans rien compter deux fois. | `documents.valider_document`, `documents.plus_ancien_en_attente`, `documents.corriger_date` |
| **6. Prix enregistrés** | Les lignes validées vont dans `lignes_facture` (prix payés) ou `lignes_devis` (prix proposés). | `documents.valider_document`, `base_donnees.py` |
| **7. Alertes** | Pour chaque produit, le code compare le nouveau prix au précédent chez le même fournisseur, et aux devis des autres fournisseurs (30 derniers jours). Il y a alerte si la variation dépasse 3 % **et** pèse au moins 5 €/mois, ou dépasse 8 %. Il calcule aussi l'impact mensuel et l'économie possible. | `calculs.calculer_alertes`, `alertes.creer_alertes` |
| **8. Rédaction** | Les alertes sont créées tout de suite avec des textes modèles. L'IA rédige ensuite, en arrière-plan, le texte de l'alerte et le message de négociation. Chaque chiffre de son texte est vérifié ; un texte faux est remplacé par le modèle. | `agents/agent_redaction.py`, `alertes.rediger_alertes` |
| **9. Écrans** | Les écrans lisent l'API : alertes et décisions, prix, historique, documents en attente. Le marché vient des indices publics de l'INSEE, gardés une journée en mémoire. Si l'INSEE ne répond pas, le bloc est caché. | `GET /alertes`, `GET /prix`, `GET /historique`, `GET /documents`, `marche.py` |
| **10. Décision** | Négocier, changer de fournisseur ou garder ; « Annuler » juste après, ou « Changer d'avis » plus tard. Le message copié ou envoyé est noté, pour ne pas le renvoyer par erreur. | `alertes.enregistrer_decision`, `alertes.annuler_decision`, `alertes.noter_message_envoye` |

### Les routes de l'API

| Route | Rôle |
|---|---|
| `POST /documents/facture`, `POST /documents/devis` | Envoyer un document (réponse `202`, lecture en arrière-plan) |
| `GET /documents`, `GET /documents/{id}` | Documents en attente, et où en est la lecture |
| `POST /documents/{id}/type` | Confirmer l'autre type (facture ou devis), sans relire |
| `POST /documents/{id}/date` | Corriger la date avant de valider : enregistrée tout de suite, l'ordre de validation est recalculé |
| `POST /documents/{id}/validation` | Valider (avec les corrections) ou refuser |
| `GET /alertes` | Alertes à décider, hausses de la semaine, dernières décisions |
| `POST /decisions` | Enregistrer une décision |
| `POST /decisions/{id}/annulation`, `POST /decisions/{id}/message-envoye` | Annuler une décision ; noter que le message est parti |
| `GET /prix` | Mes prix, avec le marché français |
| `GET /historique` | Les 100 derniers documents validés, avec leurs lignes |
| `GET /health` | Le serveur répond |

### Choix de conception

- **Modules séparés.** Les fichiers `routes_*.py` traduisent seulement le web (demandes, erreurs). Les règles sont dans `documents.py`, `calculs.py`, `alertes.py`, `prix.py`, `marche.py` et `historique.py`. On peut donc les tester sans serveur.
- **Héritage.** `Agent` est la classe mère des agents : température 0, réponse JSON vérifiée, deuxième essai, consignes lues dans `prompts/`. `AgentLecture` et `AgentRedaction` en héritent. `ClientIA` est l'interface que chaque fournisseur d'IA implémente : `ClientGemini`, `ClientGroq`, `ClientMistral`. On change d'IA sans toucher aux agents.
- **Encapsulation.** `BaseDonnees` est le seul endroit qui parle à Supabase : lire, ajouter, modifier, supprimer, toujours avec un filtre. `Marche` cache l'INSEE derrière `pour_produit()` et `vue_ensemble()`.
- **Méthodes choisies selon leur rôle.** Méthodes d'instance quand elles utilisent l'état (`Marche.fiche`), `@classmethod` pour construire (`Marche.depuis_xml`), `@staticmethod` pour les outils sans état (`Marche.au_rythme`, `Agent.extraire_json`), `@property` pour une valeur calculée (`Serie.mois`).
- **Idempotence.** Valider deux fois, cliquer deux fois ou revalider après une coupure ne compte jamais rien deux fois : index unique en base, statut écrit en dernier, vérification avant chaque ajout.
- **Jamais de clé dans le code.** Les clés sont dans les variables d'environnement de Render, et dans un `.env` local jamais envoyé sur GitHub.

### Les tests

Environ 145 tests, sans internet ni clé : une fausse base Supabase, une fausse IA et une fausse réponse de l'INSEE. Ils passent avec `unittest` et avec `pytest`.

```bash
cd backend
python -m unittest discover tests
```

---

## Le travail sur les données

Le binôme data (Audrey, Jane) a préparé les données qui nourrissent la démonstration et l'argument chiffré. Tout est dans [`data/`](data/README.md) :

| Travail | Résultat | Où |
|---|---|---|
| Sources de prix | Aucun fournisseur ne publie un historique de prix complet : 3 sur 10 ont des prix publics ponctuels | [`data/SOURCES_PRIX.md`](data/SOURCES_PRIX.md), [`data/COMPTE_RENDU_PRIX.md`](data/COMPTE_RENDU_PRIX.md) |
| Format des données | Fournisseurs, produits, relevés de prix, indices du marché | [`data/FORMAT_DONNEES.md`](data/FORMAT_DONNEES.md), `data/schema/` |
| Base de prix simulée sur 2 ans | Prix de janvier 2025 à décembre 2026, calés sur la vraie série INSEE de la farine, toujours marqués « simulé » | [`data/BACKTEST_PRIX_SIMULES.md`](data/BACKTEST_PRIX_SIMULES.md) |
| Scénarios fournisseurs | Meilleur, moyen et pire fournisseur sur 2 ans : environ 270 € à 470 € d'économie par mois | [`data/SCENARIOS_FOURNISSEURS.md`](data/SCENARIOS_FOURNISSEURS.md) |
| Factures et devis fictifs | Documents réalistes pour tester l'application et la démo | [`data/FACTURES_DEVIS_FICTIFS.md`](data/FACTURES_DEVIS_FICTIFS.md) |
| Choix de l'IA de lecture | Benchmark de plusieurs IA sur les mêmes factures : Gemini retenu | [`docs/BENCHMARK_IA.md`](docs/BENCHMARK_IA.md) |
| Données personnelles (RGPD) | Circuit des données, prestataires, durée de conservation | [`docs/RGPD.md`](docs/RGPD.md) |

## Lancer en local

| Partie | Mode d'emploi |
|---|---|
| Serveur (FastAPI) | [`backend/README.md`](backend/README.md) : installation, `.env`, démarrage, adresses à tester |
| Écrans (Vue.js) | [`frontend/README.md`](frontend/README.md) : `npm install`, puis `npm run dev` |
| Base (Supabase) | [`backend/sql/creer_la_base.sql`](backend/sql/creer_la_base.sql), à coller une fois dans l'éditeur SQL de Supabase |

## Organisation du dépôt

```
backend/     Serveur FastAPI : lecture, calculs, alertes, marché, tests
frontend/    Écrans Vue.js
data/        Données : sources de prix fournisseurs, compte rendu, scénarios, backtest, factures fictives
docs/        Architecture, base de données, déploiement, benchmark IA, RGPD, règles de contribution
reference/   Démo d'origine des CMO et documents de test fictifs
```

Pour aller plus loin : [architecture](docs/ARCHITECTURE.md), [base de données](docs/BASE_DE_DONNEES.md), [déploiement](docs/DEPLOIEMENT.md), [choix de l'IA](docs/BENCHMARK_IA.md), [données personnelles](docs/RGPD.md), [comment contribuer](docs/CONTRIBUER.md).

## Organisation du travail

- **Branches :** `feat/...` → `product` (binôme produit) ou `data` (binôme data) → `dev` (mis en ligne automatiquement) → `main` (version rendue).
- **Un ticket par tâche**, une Pull Request relue par une autre personne avant chaque fusion.
- **Commits :** `type(portée): description (#ticket)`, par exemple `feat(backend): ... (#64)`.

## Sécurité et données

- **Aucune clé dans le code.** Le modèle de configuration est dans `.env.example`.
- **Base protégée.** Seul le serveur accède à la base (sécurité par ligne activée sur toutes les tables, aucun accès public).
- **Les photos ne sont pas gardées.** Le fichier n'est lu qu'en mémoire ; on garde seulement les lignes validées par le boulanger.
- **Documents fictifs uniquement** pour les tests et la démo.

## Limites connues

- **Une seule boulangerie, sans connexion.** Les comptes utilisateurs sont la prochaine étape.
- **IA en version gratuite (Gemini).** Elle suffit pour la démonstration. Pour un vrai client en Europe, il faudra passer à une offre payante, dont les conditions protègent ses données.
- **Pas de suivi de la négociation.** On note que le message est parti, pas la réponse du fournisseur.
- **Marché français : des tendances, pas des prix.** L'INSEE publie des indices avec un à deux mois de retard. Il n'existe pas de prix public au kilo pour la plupart des produits vendus aux pros.
- **Factures par mail :** il faut aujourd'hui les importer à la main. Les recevoir directement par mail est une piste pour la suite.

---

## Origine du projet

Mercuriale a été imaginé et prototypé par l'équipe CMO de HETIC (**Kevin, Corto, Evan et Faly**) pour le hackathon « AI Agents for Founders ». Leur version, construite avec n8n : https://github.com/kevin91420/mercuriale

Ce dépôt est la reprise en Python par l'équipe MD5 Data & IA, qui accompagne les CMO comme prestataire (data, produit, conseil).

## Équipe

| Équipe | Rôle | Membres |
|---|---|---|
| CMO | Chefs de projet : vision, besoins, décisions | Kevin, Corto, Evan, Faly |
| MD5, binôme data | Données, backtest, scénarios fournisseurs, benchmark de l'IA, RGPD, relectures | Audrey, Jane |
| MD5, binôme produit | Application, serveur, expérience utilisateur | Melvyn, Aïssatou |
