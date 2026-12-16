# Sources de prix fournisseurs (ticket #5)

Objectif : trouver des historiques de prix sur 2 à 3 ans pour 5 à 6 fournisseurs, afin
de faire le backtest (meilleur, pire et fournisseur moyen).

Recherche faite le 16/12/2026. Les fournisseurs et les produits sont ceux du format du
ticket #4 (`data/FORMAT_DONNEES.md`, branche `feat/format-fournisseurs`).

## Ce qu'il faut retenir

1. **Aucun fournisseur ne publie un historique de prix complet.** Les prix sont négociés
   client par client et se consultent avec un compte professionnel.
2. **Une seule source publique donne des prix datés sur plusieurs années : les
   promotions boulangerie-pâtisserie de Transgourmet.** Elles paraissent chaque mois et
   sont archivées sur Yumpu depuis au moins octobre 2021, avec des prix nets HT. Mais
   l'historique vérifié reste **partiel** : 5 éditions isolées entre 2021 et 2024, et
   9 éditions en 2026. 2025 n'a pas été vérifié. Ce sont aussi des **prix promo**,
   pas des prix habituels.
3. **Le beurre est souvent vendu « au cours ».** Chez Transgourmet, les beurres en cube
   et de tourage n'ont pas de prix fixe dans le catalogue : leur prix suit la cotation du
   marché. Pour le beurre, la référence est donc la cotation du RNM (FranceAgriMer), pas
   le catalogue.
4. **Les spécialistes boulangerie** (Back Europ, Gabopla, Legeay, Ducreux) ne publient
   aucun prix. Il faut un compte client ou un devis.
5. **Le marché, lui, est bien couvert.** Des sources publiques et officielles existent
   pour les 5 produits : RNM (beurre, œufs, crème), INSEE (farine), FranceAgriMer (sucre).
6. **Conséquence pour le backtest :** des données 100 % réelles par fournisseur ne sont
   pas atteignables d'ici vendredi. On propose une méthode mixte, décrite plus bas.

## Tableau des sources par fournisseur

| Fournisseur | Type | Source possible | Période | Produits | Accès | Verdict |
|---|---|---|---|---|---|---|
| Transgourmet | Généraliste | Promos « Boulangerie-Pâtisserie » mensuelles (Yumpu, profil `transgourmet.france`) | Oct. 2021 → déc. 2026, avec des trous (voir note 1) | Crème 35 % et farines spéciales (prix confirmés). Sucre et ovoproduits présents, prix non confirmés. Beurre « au cours » | Libre | **Retenu** : seule source réelle datée sur plusieurs années (prix promo, historique partiel) |
| Metro | Généraliste | Catalogue « Boulangers Pâtissiers » (promocatalogues.fr) | Édition en cours, valable jusqu'au 31/12 | Toute la gamme boulangerie, 148 pages | Libre, mais en images : il faut lire les prix à la main ou par OCR | **Retenu**, à confirmer : prix lisibles ? archives ? |
| Promocash | Généraliste | Offres promotionnelles une par une (promocatalogues.fr) | Éditions récentes seulement | Farine T55 trouvée (voir note 2) | Libre pour consulter, carte pro pour acheter | Possible, en complément |
| Pomona (EpiSaveurs, PassionFroid) | Généraliste | Fiches produits publiques, sans prix | — | — | Compte client | Écarté : aucun prix public |
| Sysco France | Généraliste | Application « Sysco : Mes commandes » | — | 8 500 références | Compte client | Écarté : aucun prix public |
| Brake France | Généraliste | Catalogues promo (promocatalogues.fr) | Éditions récentes | Peu de matières premières | Libre | Écarté : pas assez de produits suivis |
| Back Europ | Spécialiste | Page « Nos produits » : catégories seulement (farines, beurres, sucres, ovoproduits), sans prix | — | — | Commercial | Écarté, sauf si un boulanger fournit des factures |
| Gabopla (groupe Even) | Spécialiste | Intranet des adhérents de la centrale d'achat | — | — | Réservé aux clients | Écarté, sauf factures |
| Legeay (groupe Even) | Spécialiste | Intranet des adhérents de la centrale d'achat | — | — | Réservé aux clients | Écarté, sauf factures |
| Ducreux | Spécialiste | Catalogue général en ligne, sans prix (1 600 références) | — | Farines, sucres, œufs, beurres, crèmes | Devis | Écarté pour les prix. Utile pour la liste des produits |

**Note 1 (Transgourmet).** Éditions vérifiées : oct. 2021, déc. 2021, janv. 2022,
mars 2023, mai 2024, puis janv. à déc. 2026 (avril, juillet et août 2026 non trouvés).
Le profil compte 415 documents : la liste complète 2023-2025 reste à faire.
Exemple de mars 2023 : crème UHT 35 % Debic, bidon de 5 L, **7,54 € HT le litre**
(« prix nets H.T. valables du 1er au 31 mars 2023 »).
Attention : ce sont des **prix promotionnels**, donc plus bas que le prix habituel.
Les PDF du site transgourmet.fr ne servent pas d'archive : leur adresse
(`transgourmet-promo-bp-<mois>.pdf`) est réutilisée chaque année, et les éditions
septembre et novembre renvoient aujourd'hui une erreur 404. La Wayback Machine n'en a
presque rien gardé. **Yumpu est donc la seule archive.**

**Note 2 (Promocash).** Offre « Farine de blé type 55 » à **0,55 €**, valable du 09/11
au 31/12/2026. Le conditionnement (1 kg pour l'offre Caroline voisine), le HT ou TTC et le
prix habituel ne sont pas indiqués. Le catalogue Promocash La Réunion (nov. 2025) affiche
crème et beurre, mais il est écarté : les prix des DOM ne sont pas comparables à ceux de
la métropole.

## Sources de marché (référence commune à tous les fournisseurs)

Ces sources ne donnent pas de prix par fournisseur. Elles donnent la **tendance du
marché**, qui sert de référence commune dans le backtest.

| Source | Produit | Exemple vérifié le 16/12/2026 | Fréquence et historique | Accès |
|---|---|---|---|---|
| **RNM (FranceAgriMer)**, cours grossistes « restauration collective » | Beurre 82 % | Plaquette 250 g : **13,50 € HT/kg** ; micro-pain 10 g : 17,27 € HT/kg (15/12/2026) | Hebdomadaire. Historique 12 mois en ligne, export tableur | Libre |
| RNM, même marché | Œuf entier liquide | **9,03 € HT/kg**, bidon 1 kg (15/12/2026) | Idem | Libre |
| RNM, même marché | Œufs coquille M | Poules au sol : 39,94 € HT les 100 ; plein air : 48,01 € HT les 100 | Idem | Libre |
| RNM, même marché | Crème UHT | Nature 30 % MG : **7,24 € HT le litre** ; bio 35 % MG : 9,13 € HT le litre (15/12/2026). **Pas de 35 % conventionnelle** | Idem | Libre |
| RNM, même marché | Crème fraîche épaisse 30 % | 7,20 € HT, seau de 5 L (unité L ou kg à confirmer) | Idem | Libre |
| **FranceAgriMer, bulletin Info'Sucre** (prix de la Commission européenne) | Sucre blanc, prix moyen dans l'UE | **503 €/t en septembre 2026**. Pic à plus de 800 €/t en 2023 | Mensuelle. Graphique depuis 2006, bulletins en ligne depuis oct. 2023 (n° 252) | Libre (PDF) |
| RNM, MIN de Rungis | Beurre pasteurisé, œufs calibrés | Beurre : 5,20 € HT/kg (27/11/2026) ; œuf G : 15,75 € HT les 100 (16/12/2026) | Mensuelle (beurre), quotidienne (œufs) | Libre |
| FranceAgriMer, cotations reprises par l'ATLA | Beurre vrac 82 % (cube 25 kg) | Non lu (PDF illisible en texte) | Hebdomadaire, plusieurs années | Libre (PDF) |
| **INSEE**, IPC base 2025, série `011814700` | Farine de céréales | Indice **94,66** en novembre 2026 (base 100 = 2025) | Mensuelle, **depuis janvier 2015** | Libre (API BDM) |
| INSEE, prix de production « farines boulangères artisanales » (base 2015) | Farine de boulangerie | Non lu | Mensuelle, **série arrêtée** (dernière publication en base 2015 : janvier 2024) | Libre |

Points d'attention :
- **Le RNM est la meilleure source de marché** : des prix en € HT par kilo, au stade
  grossiste, pour le beurre, les œufs, l'œuf liquide et la crème. La profondeur de l'historique
  au-delà de 12 mois reste à vérifier (lien « Toutes les séries historiques »).
- **Farine** : l'IPC INSEE est un prix au consommateur, pas un prix de gros. Il donne la
  tendance, pas le niveau. La série « farines boulangères artisanales » est plus proche
  de notre cible, mais elle s'arrête début 2024.
- **Crème 35 %** : aucune cotation conventionnelle. On utilise la crème UHT 30 % du RNM
  comme **approximation**, en le signalant. Elle donne la tendance, pas le niveau exact.
- **Sucre** : le prix moyen UE est un prix de gros en tonne, sans conditionnement ni marge
  du distributeur. Il donne la tendance, pas le prix d'un sac livré à la boulangerie.
  On cite le bulletin FranceAgriMer, pas les sites qui le reprennent.
- Les séries beurre de l'IPC en base 2015 (par exemple `001765215`) sont arrêtées.

## Recommandation : les 6 fournisseurs retenus

On garde **les fournisseurs pour lesquels on peut obtenir au moins quelques prix réels**,
et on complète les autres par la méthode décrite ensuite.

| # | Fournisseur | Pourquoi |
|---|---|---|
| 1 | Transgourmet | Prix réels datés depuis 2021 (promos, historique partiel : voir note 1) |
| 2 | Metro | Catalogue boulangerie public, leader du cash & carry |
| 3 | Promocash | Catalogues promo publics, cash & carry concurrent de Metro |
| 4 | Back Europ | Spécialiste boulangerie national, cité par les CMO |
| 5 | Gabopla ou Legeay | Spécialiste régional (groupe Even) : à départager selon la région du boulanger interviewé |
| 6 | Ducreux | Spécialiste régional (Rhône-Alpes), catalogue complet pour le référentiel produits |

Pour les fournisseurs 4 à 6, aucun prix public n'existe. Ils restent dans le backtest
seulement si l'interview boulanger (jeudi) ou les CMO apportent des factures réelles.
Sinon, on les simule avec la méthode suivante, clairement marquée « simulé ».

## Méthode proposée pour le backtest

Le ticket accepte une simulation si la méthode est expliquée. On propose :

1. **Tendance du marché** : pour chaque produit, prendre la série réelle sur 3 ans
   (RNM pour le beurre, les œufs, l'œuf liquide et la crème ; INSEE pour la farine ;
   FranceAgriMer Info'Sucre pour le sucre).
2. **Niveau de chaque fournisseur** : le caler sur les prix réels observés (promos
   Transgourmet, catalogue Metro, factures de test des CMO, factures du boulanger).
   Les prix promo sont marqués `type_prix = promo` (format étendu, #29) : on ne les
   prend pas comme niveau habituel sans le signaler, car ils le sous-estiment.
3. **Prix simulé** = niveau du fournisseur × évolution du marché, plus un petit écart
   aléatoire documenté.
4. **Marquage** : chaque ligne de `releves_prix` garde son `source_type`.
   Les lignes simulées sont identifiables et jamais présentées comme réelles.

## Prochaines étapes

- [ ] Relever les prix de la promo Transgourmet de décembre 2026 et du catalogue Metro
      Boulangers Pâtissiers (valable jusqu'au 31/12) : c'est le seul mois commun, il sert
      aux scénarios meilleur / pire / moyen (#28). Vérifier d'abord que les prix Metro
      sont lisibles.
- [ ] Les éditions Transgourmet 2023-2025 ne sont pas nécessaires d'ici vendredi : la
      méthode ci-dessus fonctionne avec quelques points. À reprendre après le rendu,
      si besoin.
- [ ] Télécharger l'historique RNM (beurre, œufs, œuf liquide, crème) et vérifier s'il remonte
      à 2023.
- [ ] Récupérer la série INSEE `011814700` (farine) via l'API BDM.
- [ ] Relever le prix moyen UE du sucre dans les bulletins Info'Sucre (oct. 2023 → 2026).
- [ ] Demander aux CMO et au boulanger interviewé s'ils ont des factures réelles
      de Back Europ, Gabopla, Legeay ou Ducreux.

## Liens

- Transgourmet, profil Yumpu : https://www.yumpu.com/user/transgourmet.france
- Transgourmet, promo mars 2023 : https://www.yumpu.com/fr/document/view/67534467/promo-boulangerie-patisserie-mars-2023
- Transgourmet, promo décembre 2026 : https://www.yumpu.com/fr/document/view/71339179/promo-boulangerie-patisserie-decembre-2026
- Metro, catalogue Boulangers Pâtissiers : https://www.promocatalogues.fr/regardez/offres/catalogue-metro-3560282
- Promocash, catalogues : https://www.promocatalogues.fr/magasins/promocash/catalogues-promotions
- Promocash, farine T55 (nov.-déc. 2026) : https://www.promocatalogues.fr/magasins/promocash/offres/farine-de-ble-type-55-offre-70535624/
- Back Europ, produits : https://www.backeuropfrance.fr/nos-produits/
- Ducreux, catalogue général : https://www.ducreux-cfi.com/catalogue-general-ducreux/
- Gabopla et Legeay (groupe Even) : https://www.even.fr/fr/groupe/activites-marques/even-distribution-distributeur-specialise-francais
- Sysco France, catalogue Egalim : https://www.reussir.fr/lesmarches/sysco-france-propose-un-catalogue-egalim
- RNM, beurre : https://rnm.franceagrimer.fr/prix?BEURRE
- RNM, œufs : https://rnm.franceagrimer.fr/prix?OEUFS
- RNM, crème fraîche : https://rnm.franceagrimer.fr/prix?CREME-FRAICHE
- RNM, crème UHT : https://rnm.franceagrimer.fr/prix?CREME-UHT
- FranceAgriMer, bulletins Info'Sucre : https://www.franceagrimer.fr/chiffre-et-analyses-economiques/infosucre
- Info'Sucre n° 284 (30/10/2026) : https://www.franceagrimer.fr/sites/default/files/2026-11/Infosucre%20284%202026%2010%2030.pdf
- INSEE, IPC farine de céréales base 2025 : https://www.insee.fr/fr/statistiques/serie/011814700
- RNM, cotations sur data.gouv.fr : https://data.gouv.fr/en/datasets/cotations-du-reseau-des-nouvelles-des-marches
- Cotations ATLA (beurre, d'après FranceAgriMer) : https://www.clal.it/upload/COTATIONS%20ATLA%20-%20Semaine%2019%202026.pdf
- INSEE, IPC beurre base 2015 (série arrêtée) : https://www.insee.fr/fr/statistiques/serie/001765215
