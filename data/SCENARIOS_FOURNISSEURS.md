# Combien un boulanger gagne à choisir le bon fournisseur (ticket #28)

*Binôme data MD5, 17/12/2026. Pour l'équipe CMO : l'argument commercial chiffré
demandé par Hakim. À lire avec les limites en fin de page.*

## En bref

Dans notre simulation, pour une petite boulangerie-pâtisserie :

- **avec un seul fournisseur pour tout**, choisir le moins cher fait économiser environ
  **4 %**, soit **près de 270 € par mois** (environ 3 250 € par an) ;
- **en prenant le moins cher pour chaque produit** (3 fournisseurs), l'économie monte à
  environ **6 %**, soit **près de 470 € par mois** (environ 5 650 € par an).

C'est **un ordre de grandeur, pas une mesure** : les prix des fournisseurs sont
estimés, car aucun ne publie ses prix (voir [`COMPTE_RENDU_PRIX.md`](./COMPTE_RENDU_PRIX.md)).

## La question

Hakim a demandé de comparer trois façons d'acheter sur 2 ans, de janvier 2025 à
décembre 2026 :

- **toujours le meilleur fournisseur** : le moins cher en moyenne, sans en changer ;
- **un fournisseur moyen** : la référence ;
- **toujours le pire fournisseur** : le plus cher en moyenne.

## Le panier d'achats

Un panier mensuel type pour une petite boulangerie-pâtisserie. **Ces quantités sont des
hypothèses**, à remplacer par les réponses de l'interview du boulanger.

| Produit | Quantité par mois |
|---|---|
| Farine T55 | 3 000 kg |
| Beurre de tourage AOP | 250 kg |
| Œufs | 3 000 |
| Crème liquide 35 % | 150 L |
| Sucre blanc | 400 kg |

Au prix d'un fournisseur moyen, ce panier coûte **environ 7 300 € HT par mois**.

## Résultats

| Produit | Coût moyen par mois | Meilleur fournisseur | Économie | Pire fournisseur | Surcoût |
|---|---|---|---|---|---|
| Farine T55 | 2 272 € | Promocash | −10,1 % (228 €) | Back Europ | +9,0 % |
| Beurre de tourage | 2 217 € | Gabopla | −3,9 % (87 €) | Promocash | +2,9 % |
| Œufs | 1 357 € | Promocash | −6,6 % (90 €) | Back Europ | +4,4 % |
| Crème 35 % | 1 093 € | Back Europ | −3,4 % (38 €) | Transgourmet | +5,0 % |
| Sucre | 378 € | Promocash | −7,4 % (28 €) | Back Europ | +4,4 % |
| **Panier complet** | **7 318 €** | | **−6,4 % (471 €)** | | **+5,5 %** |

**Attention :** le total « −6,4 % » suppose d'acheter chaque produit chez son meilleur
fournisseur, soit **3 fournisseurs** : Promocash (farine, œufs, sucre), Gabopla (beurre)
et Back Europ (crème). Entre le meilleur et le pire fournisseur de chaque produit,
l'écart atteint **environ 870 € par mois** sur ce panier.

### Avec un seul fournisseur pour tout le panier

Beaucoup de boulangers achètent l'essentiel chez un seul grossiste. Coût du même panier
chez chacun des 6 fournisseurs :

| Fournisseur | Coût du panier par mois | Écart à la moyenne |
|---|---|---|
| Promocash | 7 047 € | **−3,7 %** (−271 €) |
| Metro | 7 243 € | −1,0 % |
| Transgourmet | 7 245 € | −1,0 % |
| Gabopla | 7 379 € | +0,8 % |
| Ducreux | 7 434 € | +1,6 % |
| Back Europ | 7 561 € | +3,3 % |

Entre le moins cher et le plus cher, l'écart est d'environ **510 € par mois**.

Changer de fournisseur **chaque mois** pour toujours prendre le moins cher ne rapporte
presque rien de plus (−6,5 % au lieu de −6,4 %). L'économie vient du choix d'un bon
fournisseur, pas de changements fréquents.

## Comment le présenter

L'exemple de Hakim : 15 000 € d'achats par mois et 5 % d'économie, soit 750 € par mois.
Notre simulation donne **un ordre de grandeur proche, entre 4 et 6 %**, sur les seules
matières premières, selon que le boulanger garde un seul fournisseur ou répartit ses
achats.

Formulation proposée :

> « *Dans notre simulation sur 2 ans, une boulangerie qui achète environ 7 300 € de
> matières premières par mois économiserait entre 270 et 470 € par mois : environ 4 %
> en choisissant le grossiste le moins cher, et jusqu'à 6 % en prenant le moins cher
> pour chaque produit. Mercuriale l'aide à les repérer à partir de ses propres factures
> et des devis qu'il reçoit.* »

## Limites à annoncer

- **Les prix des fournisseurs sont estimés.** Aucun fournisseur ne publie ses prix
  habituels : les niveaux de prix sont des hypothèses plausibles, au mieux appuyées sur
  une promotion réelle. L'économie calculée **dépend directement de ces hypothèses**.
- **La tendance du marché est la même pour tous les fournisseurs.** Elle vient de la
  vraie série INSEE pour la farine, et d'hypothèses documentées pour les autres
  produits. Elle ne change donc pas l'écart entre fournisseurs.
- **Le panier est une hypothèse.** Avec d'autres quantités, le montant en euros change.
  Le pourcentage, lui, varie peu.
- **Le prix n'est pas le seul critère.** La fiabilité des livraisons et la qualité
  comptent aussi pour le boulanger, et ne sont pas mesurées ici.
- Pour un chiffre réel, il faudrait les factures de quelques boulangers sur plusieurs
  mois.

## Détails techniques

- Base de prix simulée : [`BACKTEST_PRIX_SIMULES.md`](./BACKTEST_PRIX_SIMULES.md)
  (ticket #30), 6 fournisseurs, 5 produits, 24 mois.
- Calcul : [`scripts/scenarios_fournisseurs.py`](./scripts/scenarios_fournisseurs.py).
  Il écrit le détail dans `data/resultats/scenarios_fournisseurs.csv` (par produit) et
  `data/resultats/scenarios_un_seul_fournisseur.csv` (un seul fournisseur). Pour le relancer :
  `python data/scripts/scenarios_fournisseurs.py`.
