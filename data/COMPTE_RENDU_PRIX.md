# Compte rendu : les prix des fournisseurs (ticket #26)

*Binôme data MD5, 17/12/2026. Pour l'équipe CMO et le rendu DevPost. Le détail des
sources et des liens se trouve dans [`SOURCES_PRIX.md`](./SOURCES_PRIX.md).*

## En bref

Mercuriale ne récupère pas automatiquement les prix des fournisseurs, parce que ces
prix ne sont pas publics. **C'est le boulanger qui apporte ses propres prix** : ses
factures et les devis qu'il reçoit. Pour situer ces prix, l'outil s'appuie sur des
**cours du marché officiels et gratuits**.

## Ce qu'on cherchait

Les prix de 5 à 6 fournisseurs des boulangers, sur 2 à 3 ans, pour 5 matières
premières : farine, beurre, œufs, crème et sucre. Le but était de comparer trois
scénarios (toujours le meilleur fournisseur, toujours le pire, un fournisseur moyen)
et d'en tirer un argument chiffré.

## Ce qu'on a trouvé

On a étudié les 10 fournisseurs de la liste des CMO.

| Fournisseurs | Ce qui est public |
|---|---|
| **Transgourmet** | Des promotions boulangerie chaque mois, archivées en ligne depuis 2021. Historique partiel, et ce sont des prix promo. |
| **Metro** | Un catalogue boulangerie en cours (jusqu'au 31/12/2026), sans archives. |
| **Promocash** | Quelques promotions récentes, une par une. |
| Brake France | Des promotions, mais presque pas de matières premières. |
| Pomona, Sysco France | Aucun prix : il faut un compte client. |
| Back Europ, Gabopla, Legeay, Ducreux (spécialistes boulangerie) | Aucun prix : compte client ou devis. |

**3 fournisseurs sur 10 ont des prix exploitables**, et aucun ne publie un historique
complet.

## Pourquoi on ne récupère pas les prix automatiquement

1. **Les prix sont négociés client par client.** Le prix payé dépend du volume, de la
   région et de la relation commerciale. Un prix public, quand il existe, n'est pas
   celui que paie un boulanger donné.
2. **Les prix publics ne sont pas comparables entre eux.** Ce sont surtout des promotions,
   valables un mois, à des dates différentes selon le fournisseur. Il n'y a **aucun
   historique commun** à plusieurs fournisseurs. Le seul mois comparable est décembre
   2026, chez Transgourmet et Metro.
3. **Le relevé automatique (scraping) pose des questions juridiques.** La reprise
   automatisée de catalogues est encadrée par les conditions d'utilisation de chaque
   site et par le droit des producteurs de bases de données (Code de la propriété
   intellectuelle, articles L341-1 et suivants). Ce serait de plus fragile : les
   catalogues Metro sont des images, et Transgourmet réutilise chaque année la même
   adresse pour ses PDF.

## Ce qui est fiable : les cours du marché

Des sources publiques, officielles et gratuites couvrent les 5 produits.

| Produit | Source | Exemple |
|---|---|---|
| Beurre, œufs, crème | **RNM** (FranceAgriMer), prix de gros chaque semaine | Beurre en plaquette 250 g : 13,50 € HT/kg (15/12/2026) |
| Farine | **INSEE**, indice mensuel des prix de la farine | −8,5 % entre janvier 2025 et novembre 2026 |
| Sucre | **FranceAgriMer**, bulletin Info'Sucre (prix moyen européen) | 503 €/t en septembre 2026, contre plus de 800 €/t en 2023 |

Ces sources donnent la **tendance du marché**, pas le prix exact d'un sac livré à la
boulangerie. Elles permettent de dire au boulanger : « *le marché de la farine baisse,
votre fournisseur augmente* ». Les concurrents étudiés ne disent pas d'où vient leur
« prix du marché » : citer une source officielle est un argument de transparence.

## La solution retenue

Décidée avec les CMO le 16/12 :

- **Deux boutons d'import** :
  - **Facture** : le prix réellement payé, qui alimente l'historique ;
  - **Devis ou catalogue** : un prix proposé par un fournisseur, y compris un fournisseur
    chez qui le boulanger n'achète pas encore.
- L'application compare ses prix payés aux devis reçus et à la tendance du marché.
- **Pour la démonstration**, les factures et les devis sont fictifs mais réalistes, et
  marqués « données de démonstration ».

## Limites à annoncer avec l'argument commercial

- Les scénarios meilleur / pire / moyen (#28) reposent sur une **base de prix simulée**.
  Les niveaux de prix des fournisseurs sans prix public sont **supposés**. L'économie
  calculée dépend donc de ces hypothèses : c'est **un ordre de grandeur, pas une mesure**.
- Les prix publics trouvés sont surtout des **promotions** : ils sous-estiment le prix
  habituel.
- Les cours du marché sont des **prix de gros ou des indices**. Ils donnent la tendance,
  pas le niveau.
- Pour obtenir de vrais chiffres, il faudrait les factures de quelques boulangers sur
  plusieurs mois.
