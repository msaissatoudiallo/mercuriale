# Factures et devis fictifs (ticket #27)

13 documents **fictifs mais réalistes**, marqués `"demo": true`, générés par
`data/scripts/generer_documents_fictifs.py` — décision du call CMO du 16/12 :
pas de scraping de vrais prix fournisseurs (impossible, voir
`data/SOURCES_PRIX.md`, #5), mais des documents de démonstration ancrés sur les
vraies données qu'on a pu vérifier.

## Pourquoi ce format (JSON + CSV, pas de PDF/image)

Le délai (livraison MD5 jeudi 17/12 au soir) ne permet pas d'ajouter une
librairie de génération de documents visuels (aucune n'existe dans le dépôt).
Chaque document est un JSON qui imite ce que l'agent de lecture (#18)
produirait dans `documents.lignes_lues` (schéma `docs/BASE_DE_DONNEES.md`,
PR #34, ticket #25) : sert de jeu de test pour Melvyn (#18, #19) sans attendre
de vrais fichiers scannés. Les 10 images originales des CMO (`Factures/`)
restent la référence visuelle si le ticket #11 aboutit ; ce ticket ne les
remplace pas.

## Où sont les documents

`data/documents_fictifs/*.json` : 8 factures (prix réellement payé) et 5 devis
(prix proposé, dont 3 par des fournisseurs **hors liste actuelle** du
boulanger — Promocash, Ducreux, Gabopla — pour tester le scénario "moins cher
ailleurs" qui justifie le tunnel devis).

Chaque ligne a aussi été dérivée dans `data/schema/releves_prix.csv`
(`observation_id` se terminant par `-L1`, `source_reference` = nom du fichier
JSON — à ne pas confondre avec les 5 premières lignes `exemple_fictif`, qui
illustrent juste le format et n'ont jamais été des documents réels).

## Ancrage dans le réel

| Document | Prix | Source |
|---|---|---|
| Factures Transgourmet, crème 35% | 7,50 € puis 7,75 €HT/L | proche du prix réel vérifié par Jane : 7,54 €HT/L (promo mars 2023, `SOURCES_PRIX.md`) |
| Devis Promocash, farine T55 | 0,55 € | prix réel de l'offre "Caroline" (`SOURCES_PRIX.md`, note 2) — HT/TTC non précisé à la source, HT supposé ici, marqué en doute |
| Beurre tourage (Back Europ, Ducreux, Gabopla) | 8,50 à 8,98 €/kg | aucun prix public (confirmé par `SOURCES_PRIX.md`) ; fourchette estimée autour de la cotation RNM beurre plaquette (13,50 €HT/kg, produit différent, voir `FORMAT_DONNEES.md`) et des prix Back Europ eux-mêmes |

Toute ligne sans source réelle a `doute: true` et un `motif_doute` qui dit
explicitement qu'elle est estimée — jamais présentée comme un vrai prix
(même logique que `source_type = simule`, #29).

## Scénarios couverts

- **Déclenche l'alerte** : farine T55 chez Moulin de la Vallée, 0,79 → 0,97 €/kg
  HT entre octobre et novembre (+23 %), largement au-dessus du seuil de 3 %.
- **Ne déclenche pas l'alerte** : beurre tourage AOP chez Back Europ, 8,75 → 8,98 €/kg
  HT (+2,6 %, sous le seuil) ; crème chez Transgourmet, 7,50 → 7,75 €/L HT
  (+3,3 %, au-dessus de 3 % mais sans doute sous le seuil des 5 €/mois — à
  valider avec Melvyn selon le volume retenu, point 1 de sa section 11.1).
- **Moins cher ailleurs** (2 cas, voir l'ordre d'import ci-dessous) :
  - le beurre tourage AOP chez Gabopla (devis, 8,50 €/kg) est moins cher que
    chez Back Europ (facture, 8,75-8,98 €/kg), alors que Gabopla n'est pas un
    fournisseur actuel du boulanger ;
  - la crème chez Back Europ (devis, 7,00 €/L) est moins chère que chez
    Transgourmet (facture, 7,50-7,75 €/L).
- **Ligne à vérifier** : une facture Moulin de la Vallée a une confiance de
  0,75 (< 0,8) et `doute: true`, pour tester cette règle (section 11.1,
  point 5).
- **Promo non comparée** : le devis Promocash (farine T55) est une promo
  (`type_prix = promo`) — l'appli ne le compare pas à un prix habituel (une
  promo ne se compare pas à un prix habituel). Rien à vérifier côté données,
  c'est géré dans les calculs (#20).

## Ordre d'import pour la démo

L'appli compare **au moment de la validation d'une facture**, avec les devis
déjà présents en base. Pour que les 2 scénarios "moins cher ailleurs"
se déclenchent pendant la démo, il faut importer **les devis avant les
factures correspondantes** :

1. Les 5 devis (`devis_*.json`)
2. Les 8 factures (`facture_*.json`)

Dans cet ordre, la validation de la facture Back Europ (beurre) voit déjà le
devis Gabopla, et la validation de la facture Transgourmet (crème) voit déjà
le devis Back Europ — les 2 alertes "moins cher ailleurs" se déclenchent, en
plus de la hausse de farine.

## Regénérer

```bash
source .venv/bin/activate
python data/scripts/generer_documents_fictifs.py
```

Le script est déterministe (données en dur, pas d'aléatoire) : relancer ne
change aucune valeur, seulement utile après une modification du script.

## Note sur les noms de champs

Le JSON a deux champs qui s'appellent `prix_unitaire_ht` à des niveaux
différents et ne veulent pas dire la même chose :
- dans le JSON de chaque document : prix de l'unité **telle que facturée**
  (ex. prix du carton, repris de `lignes_facture`/`lignes_devis`, #25) ;
- dans `releves_prix.csv` : prix **ramené au kilo/litre** (`prix_par_unite_base`
  du JSON), la base de comparaison du format data (#4/#29).
