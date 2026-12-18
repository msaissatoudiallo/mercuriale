# La base de données de Mercuriale (ticket #25)

Ce document décrit les tables de la base de l'application : ce que chacune contient, ses colonnes et les liens entre elles. Il sert à créer notre base Supabase (#22) et au schéma d'architecture (#12).

## D'où vient ce schéma

La démo des CMO utilise une base Supabase de **7 tables**. Leur script de création se trouve dans leur dépôt ([kevin91420/mercuriale](https://github.com/kevin91420/mercuriale)), fichier `supabase/nouvelle_base_mercuriale_complete.sql` (version du 19/11/2026). Le workflow n8n utilise bien ces 7 tables.

On **reprend leur structure** (les colonnes et les contrôles ont fait leurs preuves dans la démo) et on l'**adapte** aux décisions du 16/12 :

1. **Une boulangerie ne voit que ses données** (brief CMO, point 15) : une table `boulangeries`, et un lien vers elle dans chaque table.
2. **Les devis sont séparés des factures** (call du 16/12) : deux tunnels, deux tables de lignes.
3. **Une table `fournisseurs`** : un fournisseur a un identifiant, plusieurs noms possibles (« LEDUC SAS » et « Grossiste Leduc ») et des coordonnées pour préremplir le message de négociation (brief CMO, point 23).
4. **Les fichiers envoyés ne sont plus stockés dans la base** : ils ne sont enregistrés nulle part : le serveur les garde en mémoire le temps de la lecture, puis les oublie (depuis le 17/12, #57).

## Les tables, en un coup d'œil

| Table | À quoi elle sert | Table des CMO d'origine |
|---|---|---|
| `boulangeries` | une ligne par boulangerie cliente | *nouvelle* |
| `fournisseurs` | les fournisseurs d'une boulangerie, leurs autres noms et leurs coordonnées | *nouvelle* (les CMO écrivent le nom en texte libre) |
| `documents` | chaque facture ou devis envoyé, et son statut (en attente, validé, refusé…) | `a_valider` |
| `lignes_facture` | les prix **réellement payés**, ligne par ligne, après validation | `lignes_facture` |
| `lignes_devis` | les prix **proposés** par un fournisseur (devis, catalogue, tarif), après validation | `prix_fournisseurs` |
| `alertes` | les alertes de hausse ou de « moins cher ailleurs » | `alertes` |
| `decisions` | le choix du boulanger pour chaque alerte : Négocier, Changer ou Garder | `decisions` |
| `marche_cache` | les tendances du marché (INSEE, BCE), communes à toutes les boulangeries | `marche_cache` |

La table `a_valider_fichiers` des CMO (le fichier en base64 dans la base) disparaît : voir « Les fichiers envoyés » plus bas.

## Le diagramme

```mermaid
erDiagram
    boulangeries ||--o{ fournisseurs : "a"
    boulangeries ||--o{ documents : "envoie"
    fournisseurs ||--o{ documents : "émet"
    documents ||--o{ lignes_facture : "facture validée"
    documents ||--o{ lignes_devis : "devis validé"
    fournisseurs ||--o{ lignes_facture : "facture"
    fournisseurs ||--o{ lignes_devis : "propose"
    boulangeries ||--o{ alertes : "reçoit"
    documents ||--o{ alertes : "déclenche"
    alertes ||--o| decisions : "une décision au plus"

    boulangeries {
        uuid id PK
        text nom
        text email
    }
    fournisseurs {
        bigint id PK
        uuid boulangerie_id FK
        text nom
        text_array autres_noms
        text email
        text telephone
    }
    documents {
        bigint id PK
        uuid boulangerie_id FK
        text type_document "facture ou devis"
        text statut
        bigint fournisseur_id FK
        jsonb lignes_lues
    }
    lignes_facture {
        bigint id PK
        bigint document_id FK
        bigint fournisseur_id FK
        text produit
        numeric prix_par_unite_base
    }
    lignes_devis {
        bigint id PK
        bigint document_id FK
        bigint fournisseur_id FK
        text produit
        numeric prix_par_unite_base
        date date_fin_validite
    }
    alertes {
        bigint id PK
        uuid boulangerie_id FK
        bigint document_id FK
        text type_alerte
        numeric variation_pct
        numeric impact_mensuel
    }
    decisions {
        bigint id PK
        bigint alerte_id FK
        text choix
    }
    marche_cache {
        int id PK
        text insee_xml
        text bce_csv
    }
```

Le diagramme ne montre que les colonnes principales. Le détail est ci-dessous.

## Le détail des colonnes

Les colonnes reprises telles quelles des CMO sont marquées « CMO ». Les colonnes ajoutées sont marquées **« nouveau »**. Chaque table a aussi `id` (identifiant) et `created_at` (date de création), comme chez les CMO.

### `boulangeries` (nouveau)

| Colonne | Type | Rôle |
|---|---|---|
| `id` | uuid | identifiant ; plus tard, le même que le compte de connexion (bonus « comptes par boulangerie ») |
| `nom` | texte | nom affiché, et utilisé dans le message de négociation |
| `email` | texte | e-mail de contact |
| `demo` | booléen | vrai pour la boulangerie de démonstration |

Pour jeudi, une seule boulangerie de démonstration suffit. Les comptes par boulangerie (bonus) n'auront qu'à remplir cette table.

### `fournisseurs` (nouveau)

| Colonne | Type | Rôle |
|---|---|---|
| `boulangerie_id` | uuid → `boulangeries` | à qui appartient la fiche |
| `nom` | texte | nom affiché (« Grossiste Leduc ») |
| `autres_noms` | liste de textes | noms lus sur les documents (« LEDUC SAS »), pour ne pas couper l'historique |
| `slug` | texte | identifiant du binôme data (`back-europ`), quand le fournisseur est dans `data/schema/fournisseurs.csv` |
| `email`, `telephone`, `contact` | texte | pour préremplir le message de négociation |

Unique : (`boulangerie_id`, `nom`).

### `documents` (ex `a_valider`)

| Colonne | Type | Rôle | Origine |
|---|---|---|---|
| `boulangerie_id` | uuid → `boulangeries` | à qui appartient le document | nouveau |
| `type_document` | `facture` ou `devis` | le bouton utilisé par le boulanger | CMO, valeurs fixées |
| `statut` | `en_attente`, `validee`, `refusee`, `expiree` | où en est le document | CMO (`info` et `vue` retirés, voir plus bas) |
| `fournisseur_id` | bigint → `fournisseurs` | rempli à la validation | nouveau (texte libre chez les CMO) |
| `fournisseur_lu` | texte | le nom tel que l'IA l'a lu | CMO (`fournisseur`) |
| `numero_document`, `date_document` | texte, date | pour repérer les doublons | CMO |
| `nom_fichier`, `chemin_fichier` | texte | nom d'origine ; `chemin_fichier` reste vide, car aucun fichier n'est enregistré | CMO + nouveau |
| `lignes_lues` | jsonb | les lignes lues par l'IA, avant validation | CMO (`lignes`) |
| `nb_lignes`, `nb_doutes` | entier | résumé pour l'écran Valider | CMO |
| `qualite_image`, `informations` | texte | remarques de l'IA (photo floue…) | CMO |
| `corrections` | jsonb | ce que le boulanger a corrigé avant de valider | CMO (`reponse`) |
| `traite_le` | date et heure | date de validation ou de refus | CMO |
| `modele_ia` | texte | le modèle qui a lu le document (trace des étapes) | nouveau |
| `demo` | booléen | document de démonstration | nouveau |

Doublon : même `boulangerie_id`, même `fournisseur_id`, même `numero_document`, déjà validé ou en attente → refusé (règle des CMO).

Chez les CMO, `a_valider` sert aussi de boîte à messages (`genre` : doublon, illisible, résumé du lundi ; statuts `info` et `vue`). Pour jeudi, on garde seulement les documents : l'API renvoie directement le message « doublon » ou « illisible » à l'écran. Le résumé du lundi n'est pas prévu.

### `lignes_facture` (CMO, + liens)

Une ligne = un produit sur une facture validée.

| Colonne | Type | Rôle |
|---|---|---|
| `boulangerie_id`, `document_id`, `fournisseur_id` | liens | nouveau |
| `numero_document`, `date_document` | texte, date | CMO |
| `libelle_exact` | texte | le libellé tel qu'écrit sur la facture |
| `produit` | texte | le nom normalisé (« Beurre de tourage 82 % ») |
| `quantite`, `prix_unitaire_ht`, `montant_ht` | nombres | ce qui est écrit sur la facture |
| `poids_ou_volume_unitaire`, `unite_contenance`, `nb_unites_par_colis` | nombre, texte, nombre | pour le calcul du prix au kilo |
| `unite_base` | `kg`, `L` ou `unite` | l'unité de comparaison |
| `quantite_base`, `prix_par_unite_base` | nombres | **calculés par le code**, jamais par l'IA |
| `confiance`, `doute`, `motif_doute` | nombre, booléen, texte | les lignes « à vérifier » |

### `lignes_devis` (ex `prix_fournisseurs`)

Une ligne = un prix proposé sur un devis, un catalogue ou un tarif validé. Mêmes colonnes que `prix_fournisseurs` des CMO, plus :

| Colonne | Type | Rôle |
|---|---|---|
| `boulangerie_id`, `document_id`, `fournisseur_id` | liens | nouveau |
| `date_fin_validite` | date | un devis expire : au-delà, il ne sert plus à comparer (comme dans le ticket data #29) |
| `type_prix` | `habituel`, `promo` ou `au_cours` | une promo ne se compare pas à un prix habituel ; `au_cours` = prix qui suit le marché, comme le beurre (mêmes valeurs que le format data, ticket #29) |

### `alertes` (CMO, + liens)

Toutes les colonnes des CMO (`ancien_prix`, `nouveau_prix`, `variation_pct`, `quantite_30j`, `impact_mensuel`, `fournisseur_moins_cher`, `prix_moins_cher`, `ecart_pct`, `economie_mensuelle`, `alerte`, `sources`, `doutes`, `message_negociation`, `redaction_ia_conservee`), plus :

| Colonne | Type | Rôle |
|---|---|---|
| `boulangerie_id`, `document_id`, `fournisseur_id` | liens | nouveau |
| `type_alerte` | `hausse`, `moins_cher_ailleurs` ou `hausse_et_moins_cher_ailleurs` (les deux à la fois : une seule alerte, comme chez les CMO) | nouveau |

`redaction_ia_conservee` dit si le texte de l'IA a été gardé, ou remplacé par le modèle écrit en code parce qu'un chiffre ne correspondait pas (#31).

### `decisions` (CMO, + liens)

| Colonne | Type | Rôle |
|---|---|---|
| `alerte_id` | bigint → `alertes` | une seule décision par alerte (CMO) |
| `choix` | `Négocier`, `Changer de fournisseur`, `Garder` | CMO |
| `modifie_le` | date et heure | nouveau : le boulanger peut **changer d'avis** (bug signalé par les CMO le 15/12) ; on met à jour la ligne au lieu d'en créer une deuxième |

### `marche_cache` (CMO, inchangée)

Les données INSEE et BCE, mises à jour une fois par jour. Elles sont publiques et **communes à toutes les boulangeries** : pas de `boulangerie_id`.

## Les fichiers envoyés

Chez les CMO, la photo ou le PDF est enregistré dans la base (`a_valider_fichiers`, en base64) et effacé au bout de 8 jours.

Chez nous :
- le fichier n'est **jamais enregistré** : le serveur le garde en mémoire le temps de la lecture, puis l'oublie (décision du 17/12, #57) ;
- seuls les prix extraits sont gardés.

C'est plus léger pour la base et c'est un meilleur argument RGPD (brief CMO, point 16).

## Sécurité

- **RLS activée sur toutes les tables, sans règle**, comme chez les CMO : la clé publique ne voit rien. Seule notre API FastAPI lit et écrit, avec la clé `service_role`, rangée dans `.env` et dans les variables de l'hébergeur, **jamais dans le dépôt**.
- L'application (Vue.js) ne parle **jamais** directement à la base.
- Chaque requête de l'API filtre sur `boulangerie_id`. Quand les comptes arriveront, on pourra ajouter des règles RLS par boulangerie.
- Projet Supabase en **région Europe**. Supabase est une société américaine (Cloud Act) : c'est écrit dans le document RGPD (#24).

## Données de démonstration

- Une boulangerie de démonstration (`demo = vrai`).
- Les documents fictifs du binôme data (#27), envoyés par les deux boutons comme un vrai boulanger, sont marqués `demo = vrai`.
- La base de prix simulée sur 2 à 3 ans (#30) sert à l'analyse du binôme data (#28). Elle reste dans `data/` et n'est pas chargée dans l'application, sauf décision contraire.

## Ce qui reste à valider

| Question | Avec qui |
|---|---|
| Ne jamais enregistrer les fichiers, plutôt que les garder en base64 dans la base (d'abord un bucket privé, abandonné le 17/12, #57) | Melvyn |
| Retirer la boîte à messages (`genre`) et le résumé du lundi pour jeudi | Melvyn, puis CMO |
| Faut-il relier `produit` au référentiel `data/schema/produits.csv` du binôme data ? Pour jeudi, on garde le nom en texte, comme les CMO | Audrey |
| Vérifier que le script des CMO du 19/11 est bien celui qui tourne aujourd'hui | Kevin, avec l'accès à leur Supabase |
