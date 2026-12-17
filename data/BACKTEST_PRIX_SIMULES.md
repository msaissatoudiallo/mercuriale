# Base de prix simulée sur 2 ans (ticket #30)

Sert à : **#28** (scénarios meilleur / pire / moyen fournisseur, l'argument
commercial demandé par Hakim).

## Pourquoi une simulation

`data/SOURCES_PRIX.md` (#5) conclut qu'**aucun fournisseur ne publie un
historique de prix complet** : seuls 3 fournisseurs sur 10 ont des prix
publics ponctuels (Transgourmet, Metro, Promocash), et même ces prix ponctuels
ne sont pas forcément le niveau habituel (ex. Transgourmet : seul prix vérifié
sur plusieurs points, une promo de mars 2023 à 7,54 €/L — pas un prix habituel
confirmé). On construit donc une base simulée, **toujours marquée
`source_type = simule`**, jamais présentée comme réelle — méthode acceptée par
Hakim (voir le contexte MD5, section 11.4).

**Correction du 17/12** : Jane a trouvé que l'API BDM de l'INSEE est
accessible sans clé
(`https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/011814700?startPeriod=2025-01`)
et donne la vraie série mensuelle de l'indice farine (103,44 en janvier 2025 →
94,66 en novembre 2026). Cette série réelle remplace l'index plat utilisé en
premier jet. Jane a aussi repéré que des niveaux marqués `reel` dans la
première version ne l'étaient pas vraiment (Back Europ, Gabopla, Metro,
Transgourmet crème) : aucun n'était calé sur un vrai prix habituel multi-point,
seulement sur les documents fictifs du #27 ou un point réel isolé. Tous les
niveaux sont maintenant `estime` ou `estime_informe` (voir plus bas).

## Les 6 fournisseurs retenus

Les mêmes que la recommandation de Jane dans `SOURCES_PRIX.md` : Transgourmet,
Metro, Promocash (prix réels ponctuels) + Back Europ, Gabopla, Ducreux
(aucun prix public, niveau estimé).

## Les 5 produits

Un product_id représentatif par catégorie demandée par le ticket :
`farine-t55-standard`, `beurre-tourage-aop`, `oeufs-cat-a-standard`,
`creme-liquide-35-standard`, `sucre-blanc-standard`.

## Méthode (voir `data/scripts/construire_prix_simules.py`)

Pour chaque produit, chaque fournisseur, chaque mois de janvier 2025 à
décembre 2026 (24 mois) :

```
prix(mois) = niveau_fournisseur_decembre_2026 × tendance_marche(mois) × (1 + écart ±1,5%)
```

- **`niveau_fournisseur_decembre_2026`** : le niveau de référence par
  fournisseur, dans `NIVEAUX_FOURNISSEURS`. Deux étiquettes, aucune n'est un
  vrai prix habituel vérifié :
  - `estime_informe` : une donnée réelle existe et sert de repère, sans être
    le niveau habituel exact (Transgourmet crème : promo de mars 2023 à
    7,54 €/L ; Promocash farine : promo en cours à 0,55 €/kg, ajustée
    légèrement à la hausse pour approcher un niveau habituel plausible).
  - `estime` : aucune donnée réelle, fourchette plausible documentée
    (cohérence spécialiste vs généraliste). C'est le cas de **tous les
    autres niveaux**, y compris ceux qui semblaient calés sur les documents
    fictifs du #27 (Back Europ, Gabopla, Metro) : ces documents sont
    eux-mêmes fictifs, pas une source réelle.
- **`tendance_marche(mois)`** : un index relatif (1.0 = niveau de décembre
  2026), **différent par produit et honnêtement limité par les sources
  disponibles** :
  - **Farine** : suit la **vraie série mensuelle INSEE 011814700**
    (`INDICE_INSEE_FARINE` dans le script, récupérée le 17/12 sans clé sur
    l'API BDM) — mesure la consommation de farine en général, pas
    spécifiquement la T55 professionnelle (approximation déjà signalée dans
    `FORMAT_DONNEES.md`), mais c'est une vraie série, pas une forme inventée.
  - **Sucre** : déclin linéaire de 1,25 à 1,00, qui reprend le fait macro
    documenté (pic UE > 800 €/t en 2023, 503 €/t en septembre 2026,
    `SOURCES_PRIX.md`). **Le point de départ (1,25 en janvier 2025) n'a pas
    de source précise** — les bulletins Info'Sucre donnent un prix mensuel
    qui n'a pas été dépouillé faute de temps : c'est une hypothèse de forme,
    pas une mesure (remarque de Jane, PR #39).
  - **Beurre de tourage** : **pas de tendance de marché indépendante**. Le
    RNM ne cote que la plaquette 250 g (format de détail, prix différent du
    beurre professionnel de tourage — l'erreur que Jane avait repérée sur la
    PR #35). Index plat : le niveau vient uniquement des fournisseurs. Piste
    d'amélioration non faite : reprendre la forme de la tendance plaquette
    RNM comme approximation du mouvement (pas du niveau) — on n'a qu'un seul
    point RNM plaquette pour l'instant, pas un historique à en tirer.
  - **Crème** : index plat avec un pic saisonnier de +3 % en
    novembre-décembre (pâtisserie de fin d'année) — **hypothèse documentée,
    pas une mesure**.
  - **Œufs** : index plat avec un pic saisonnier de +4 % en mars-avril
    (Pâques) — **hypothèse documentée, pas une mesure**.
- **`écart ±1,5 %`** : un bruit déterministe (fonction de hachage du
  fournisseur, du produit et du mois), pas un vrai aléa — le script est
  reproductible à l'identique à chaque exécution.

## Limites à annoncer avec l'argument commercial

- **L'écart entre fournisseurs calculé à partir de ce fichier reflète les
  niveaux supposés dans `NIVEAUX_FOURNISSEURS`, pas une mesure** (remarque de
  Jane, PR #39) : la tendance de marché est la même pour tous les
  fournisseurs d'un même produit, donc l'écart meilleur/moyen ne dépend que
  des niveaux choisis. À présenter comme « économie estimée si les écarts de
  prix supposés sont corrects », pas comme un résultat mesuré.
- Le beurre de tourage n'a aucune tendance de marché publique : seule la
  dispersion entre fournisseurs est une hypothèse, pas l'évolution dans le
  temps.
- Tous les niveaux sont `estime` ou `estime_informe` — aucun n'est un prix
  habituel réellement vérifié sur plusieurs points. À remplacer dès que de
  vraies factures ou devis sont disponibles.
- Les pics saisonniers (crème, œufs) et le point de départ du sucre sont des
  hypothèses de bon sens, pas des données mesurées.

## Résultat (vérifié, après les corrections de la revue de Jane)

| Produit | Meilleur (moyenne 24 mois) | Fournisseur moyen | Écart |
|---|---|---|---|
| Farine T55 | 0,68 €/kg | 0,76 €/kg | 10,1 % |
| Beurre de tourage | 8,52 €/kg | 8,87 €/kg | 3,9 % |
| Œufs catégorie A | 0,42 €/unité | 0,45 €/unité | 6,6 % |
| Crème liquide 35 % | 7,02 €/L | 7,29 €/L | 3,7 % |
| Sucre blanc | 0,88 €/kg | 0,95 €/kg | 7,4 % |

Ordre de grandeur cohérent avec l'exemple de Hakim (5 %), sans y être calé
artificiellement — mais à présenter avec la limite ci-dessus.

## Regénérer

```bash
source .venv/bin/activate
python data/scripts/construire_prix_simules.py
```
