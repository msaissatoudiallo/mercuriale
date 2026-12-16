# Format des données de prix fournisseurs (ticket #4)

Objectif : un seul format, que le prix vienne d'un **catalogue fournisseur** (collecte
ticket #5) ou d'une **facture déposée par le boulanger** dans l'outil. Les deux
alimentent la même base, ce qui permet au champ fournisseurs de s'élargir avec le
temps au-delà des 10 identifiés au départ.

## 1. `fournisseurs`

| Champ | Type | Exemple | Note |
|---|---|---|---|
| `supplier_id` | texte (slug) | `back-europ` | identifiant stable, minuscule, sans accent |
| `supplier_name` | texte | `Back Europ` | nom affiché |
| `supplier_type` | enum | `specialiste_boulangerie` / `generaliste_restauration` / `inconnu` | `inconnu` tant qu'une facture boulanger le fait apparaître sans qu'il soit dans la liste CMO |
| `source_first_seen` | enum | `liste_cmo` / `facture_boulanger` | comment il est entré dans la base |
| `date_first_seen` | date | `2026-12-16` | |

Les 10 fournisseurs de `Liste des fournisseurs.docx` sont les premières lignes
(Back Europ, Gabopla, Legeay, Ducreux, Metro, Promocash, Transgourmet, Pomona,
Sysco France, Brake France). Tout nouveau nom lu dans une facture boulanger est
ajouté avec `source_first_seen = facture_boulanger`.

## 2. `produits`

Référentiel normalisé des matières premières suivies. **Décision : on distingue la
qualité** (ex. AOP vs standard), car le prix varie beaucoup selon la qualité et
comparer les deux fausserait le signal de hausse. "Beurre de tourage AOP - carton
20kg" (facture) et "Beurre tourage AOP" (catalogue) pointent vers le même
`product_id` ; un beurre de tourage standard a son propre `product_id`.

| Champ | Type | Exemple | Note |
|---|---|---|---|
| `product_id` | texte (slug) | `beurre-tourage-aop` | inclut la qualité dans le slug |
| `product_name` | texte | `Beurre de tourage` | |
| `qualite` | texte | `AOP` | `standard` si rien de précisé par le fournisseur |
| `category` | enum | `beurre` / `farine` / `oeufs` / `creme` / `sucre` / `autre` | périmètre matières premières, produits finis exclus (décision A5) |
| `unite_reference` | enum | `kg` / `L` / `unite` | unité utilisée pour comparer les prix |

Un même `product_name` + `category` peut donc avoir plusieurs lignes (une par
qualité) : `beurre-tourage-aop` et `beurre-tourage-standard`.

**Produits ajoutés (#29)**, remontés par Jane depuis les factures de test CMO et
le RNM : `farine-t45-standard`, `farine-t65-standard`, `farine-seigle-t130-standard`,
`oeuf-liquide-standard` (catégorie `oeufs`, unité `kg` et non `unite`, car l'œuf
liquide se vend au poids), `sucre-blanc-standard` (nouvelle catégorie `sucre`).

## 3. `releves_prix` (table centrale)

Une ligne = un prix observé, à une date, chez un fournisseur, pour un produit —
qu'il vienne d'une facture ou d'un catalogue.

| Champ | Type | Exemple | Note |
|---|---|---|---|
| `observation_id` | texte (uuid) | | |
| `supplier_id` | FK → fournisseurs | `back-europ` | |
| `product_id` | FK → produits | `beurre-tourage-aop` | |
| `libelle_brut` | texte | `Beurre tourage 82% carton 20kg` | tel que lu, avant normalisation — garde la traçabilité et sert à affiner le matching produit |
| `date_observation` | date | `2026-11-03` | date de la facture, ou date du tarif catalogue |
| `source_type` | enum | `facture_boulanger` / `catalogue_fournisseur` / `tarif_officiel` / `simule` | `simule` (#29) : fournisseur sans prix public (ex. Back Europ, Gabopla), estimé à partir de la tendance marché. Jamais présenté comme un prix réel |
| `type_prix` | enum | `habituel` / `promo` / `au_cours` | `habituel` (#29) : prix normal. `promo` : prix remisé temporaire (ex. offres Transgourmet/Promocash) — ne pas calibrer un niveau fournisseur dessus sans le signaler. `au_cours` : produit coté comme une matière première (ex. beurre), prix qui suit le marché plutôt qu'un tarif fixe |
| `source_reference` | texte | `M1_Mercuriale_Cash-Pro-Nord.pdf` ou `facture_2026-11-03_leduc.jpg` | nom du document source |
| `conditionnement_libelle` | texte | `carton 20kg` | |
| `quantite_conditionnement` | nombre | `20` | |
| `unite_conditionnement` | enum | `kg` / `L` / `unite` | |
| `prix_conditionnement` | nombre | `178.00` | prix payé ou prix catalogue pour ce conditionnement, **tel que déclaré par la source** |
| `ht_ou_ttc_source` | enum | `HT` / `TTC` | ce que la source indique réellement — **à vérifier fournisseur par fournisseur**, ne pas supposer |
| `taux_tva` | nombre | `0.055` | taux appliqué (5,5 % alimentaire en général), utilisé pour convertir en HT si la source est en TTC |
| `prix_unitaire_ht` | nombre (calculé) | `8.90` | **base de comparaison unique, toujours en HT** : `prix_conditionnement / quantite_conditionnement`, converti en HT via `taux_tva` si besoin, dans `unite_reference` du produit |
| `devise` | texte | `EUR` | |
| `date_fin_validite` | date (optionnel) | `2026-12-31` | rempli seulement si `type_prix = promo` — ne pas comparer un prix promo encore valide à un prix habituel sans le signaler |

**Décision : tout est ramené à la même échelle HT** (`prix_unitaire_ht`) avant toute
comparaison entre fournisseurs. `ht_ou_ttc_source` et `taux_tva` ne servent qu'à
tracer la conversion, jamais à comparer directement.

**Les 3 lignes de `data/schema/releves_prix.csv` sont fictives**, inventées pour
illustrer le format (`source_reference = exemple_fictif`). Elles ne correspondent
à aucune vraie source : Back Europ ne publie aucun prix public, et le prix de crème
indiqué n'est pas le prix réel observé par Jane (voir `data/SOURCES_PRIX.md`, #5).
**À ne jamais utiliser dans le backtest** — elles servent uniquement à vérifier
que le format tient, en attendant les vraies données de la collecte (#5).

## Ce que ce format permet

- **Scénarios best/moyen/pire fournisseur** (demande de Hakim) : pour un `product_id`
  et une période donnée, grouper `releves_prix` par `supplier_id`, prendre
  min / moyenne / max de `prix_unitaire_ht`.
- **Élargissement du champ fournisseurs** : un fournisseur vu uniquement dans une
  facture boulanger (`source_first_seen = facture_boulanger`) devient comparable
  aux fournisseurs catalogués dès qu'il a au moins un `releve_prix`.
- **Recommandation même hors fournisseurs actuels du boulanger** : comparer tous
  les `prix_unitaire_ht` d'un `product_id` (même qualité), peu importe le
  `supplier_id`, et proposer le moins cher en tenant compte du conditionnement
  (déjà ramené à l'unité de référence).

## 4. `fiabilite_fournisseurs` (à remplir après l'interview boulanger)

Table séparée, pas encore peuplée. Squelette posé maintenant pour que le format
soit prêt dès que les réponses de l'interview arrivent.

| Champ | Type | Exemple | Note |
|---|---|---|---|
| `supplier_id` | FK → fournisseurs | `back-europ` | |
| `delai_livraison_annonce_jours` | nombre | `2` | annoncé par le fournisseur |
| `delai_livraison_reel_jours` | nombre | `3` | déclaré par le boulanger |
| `incident_signale` | texte | `retard répété le lundi` | libre, issu de l'interview |
| `date_evaluation` | date | | |
| `source` | texte | `interview boulanger 17/12` | |

## 5. `indices_marche` (#29)

RNM, INSEE et FranceAgriMer ne sont pas des fournisseurs : ils donnent une
**tendance de marché**, pas un prix facturé à une boulangerie précise. Table
séparée pour ne pas les mélanger avec `fournisseurs`/`releves_prix`, mais
servent de référence commune et de base pour simuler les prix des fournisseurs
sans source publique (`source_type = simule`).

| Champ | Type | Exemple | Note |
|---|---|---|---|
| `date` | date | `2026-12-15` | date de la cotation ou de l'indice — **la date du prix lui-même**, pas forcément la date de publication du bulletin (ex. sucre : prix de septembre publié le 30/10) |
| `product_id` | FK → produits | `beurre-plaquette-standard` | |
| `source` | texte | `RNM` | `RNM` / `INSEE` / `FranceAgriMer` |
| `valeur` | nombre | `13.50` | tel que publié par la source |
| `unite` | texte | `EUR/kg` | varie selon la source : `EUR/kg`, `EUR/tonne`, ou un indice base 100 (ex. INSEE) — ne pas comparer deux `unite` différentes sans conversion |
| `serie_source` | texte | `RNM beurre plaquette 250g` | la série exacte citée, pour tracer ce que l'indice représente vraiment (voir note ci-dessous) |

`data/schema/indices_marche.csv` contient 3 lignes **réelles**, reprises de
`data/SOURCES_PRIX.md` (#5) : beurre RNM, farine INSEE, sucre FranceAgriMer.
Contrairement aux exemples de `releves_prix.csv`, celles-ci ne sont pas fictives.
Chacune est une **approximation à signaler**, pas une correspondance exacte :
- Le beurre RNM cote la **plaquette 250g** (produit `beurre-plaquette-standard`),
  pas le beurre de tourage utilisé en boulangerie — ne pas les confondre dans le
  backtest.
- La farine INSEE est l'indice des prix à la consommation « farine de céréales »
  en général, pas spécifiquement la T55 — une approximation de tendance, pas de
  niveau de prix.

## Décisions prises (16/12)

1. **HT/TTC** : à vérifier pour chaque fournisseur individuellement, puis tout
   ramener à la même échelle (HT) via `prix_unitaire_ht` avant comparaison.
2. **Qualité** : distinguée dans `product_id` (ex. `beurre-tourage-aop` vs
   `beurre-tourage-standard`), pas de produit générique qui mélangerait les deux.
3. **Fiabilité fournisseur** : table `fiabilite_fournisseurs` ajoutée au format,
   à peupler après l'interview boulanger (jeudi après-midi).
4. **Produits manquants, `type_prix`, `simule`, `indices_marche`,
   `date_fin_validite`** (#29) : ajoutés ci-dessus.
