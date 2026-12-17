# Architecture de Mercuriale (ticket #12)

*Équipe MD5, 17/12/2026. Pour toute l'équipe et pour les CMO : qui parle à quoi,
où sont les données, et ce que ça coûte.*

## Le schéma

```mermaid
flowchart LR
    B(["Boulanger<br/>téléphone ou PC"])

    subgraph RENDER["Render · Francfort (Europe)"]
        F["Écrans<br/>Vue.js"]
        API["Serveur<br/>FastAPI (Python)<br/><i>calculs faits par le code</i>"]
    end

    subgraph SUPA["Supabase · Paris (Europe)"]
        DB[("Base de données<br/>prix, alertes, décisions")]
        ST[("Stockage privé<br/>photos et PDF,<br/>effacés après validation")]
    end

    IA["IA de lecture<br/>Gemini (Google)"]
    INSEE["INSEE<br/>tendances du marché"]
    FO(["Fournisseurs"])

    B -->|"1 · envoie une facture ou un devis"| F
    F -->|"2 · transmet le document"| API
    API -->|"3 · range le fichier"| ST
    API -->|"4 · demande la lecture"| IA
    IA -->|"5 · lignes lues (JSON)"| API
    API -->|"6 · lignes à vérifier"| F
    F -->|"7 · le boulanger corrige et valide"| API
    API -->|"8 · enregistre les prix validés"| DB
    INSEE -->|"chaque jour"| API
    API -->|"9 · alerte et brouillon de message"| F
    B -.->|"envoie lui-même le message"| FO
```

## Les 3 règles, dans le schéma

| Règle | Où elle se voit |
|---|---|
| **1. L'IA lit, le code calcule.** | L'IA ne fait que les étapes 4 et 5 : lire le document et renvoyer les lignes. Les prix au kilo, les hausses et les comparaisons sont calculés par le serveur (`backend/calculs.py`). Quand l'IA rédige une alerte, le code vérifie chaque chiffre. |
| **2. Le boulanger valide.** | Étape 7 : aucun prix n'est enregistré (étape 8) tant que le boulanger n'a pas validé. Avant, les lignes lues par l'IA attendent dans le document, au statut « en attente ». |
| **3. Rien n'est envoyé aux fournisseurs.** | Aucune flèche ne va de Mercuriale vers les fournisseurs. Le message de négociation est un brouillon : c'est le boulanger qui l'envoie (flèche en pointillés). |

## Qui parle à qui

| Brique | Rôle | Parle à |
|---|---|---|
| **Écrans** (Vue.js) | ce que voit le boulanger : Scanner, Valider, Décision, Mes prix | uniquement le serveur, **jamais la base** |
| **Serveur** (FastAPI, Python) | reçoit les documents, appelle l'IA, fait tous les calculs, prépare les alertes | les écrans, la base, l'IA, l'INSEE |
| **Base** (Supabase, PostgreSQL) | garde les prix validés, les alertes et les décisions de chaque boulangerie | uniquement le serveur. Elle est fermée à tout autre accès |
| **Stockage privé** (Supabase) | garde la photo ou le PDF le temps de la lecture | uniquement le serveur. Le fichier est effacé après validation |
| **IA de lecture** | transforme une photo de facture en lignes (produit, quantité, prix) | répond au serveur, ne voit rien d'autre |
| **INSEE** | donne la tendance du prix de la farine et des matières premières | données publiques, lues par le serveur |

Les clés d'accès (IA, base) sont **gardées sur le serveur**, dans les variables de Render.
Elles ne sont ni dans le code, ni dans le navigateur.

## Combien ça coûte

| Service | Offre | Coût | Limite à connaître |
|---|---|---|---|
| Render (écrans et serveur) | gratuite | 0 € | le serveur s'endort après 15 minutes sans visite : le premier chargement prend environ 50 secondes |
| Supabase (base et stockage) | gratuite | 0 € | taille limitée ; un projet inactif trop longtemps est mis en pause |
| IA de lecture : Gemini (choix au #23) | gratuite | 0 € | nombre d'appels limité par jour. Gemini gratuit n'est pas autorisé pour des utilisateurs européens (voir le document RGPD, #24) |
| INSEE | publique | 0 € | données mensuelles, publiées le mois suivant (le 17/12/2026, la dernière valeur de l'indice farine était celle de novembre) |

Pour une vraie mise en service, il faudrait passer Render et Supabase en offre payante
(quelques dizaines d'euros par mois), ce qui supprime la mise en veille.

## Pour aller plus loin

- Déploiement et réglages : [`DEPLOIEMENT.md`](./DEPLOIEMENT.md)
- Tables de la base : [`BASE_DE_DONNEES.md`](./BASE_DE_DONNEES.md)
- Données personnelles et prestataires : document RGPD (ticket #24)
