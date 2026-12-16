# Base de prix simulée sur 2 ans (ticket #30)

Sert à : **#28** (scénarios meilleur / pire / moyen fournisseur, l'argument
commercial demandé par Hakim).

## Pourquoi une simulation

`data/SOURCES_PRIX.md` (#5) conclut qu'**aucun fournisseur ne publie un
historique de prix complet** : seuls 3 fournisseurs sur 10 ont des prix
publics ponctuels (Transgourmet, Metro, Promocash), et aucune série mensuelle
réelle sur 2-3 ans n'est accessible (vérifié aussi de notre côté : ni l'API
INSEE, ni le jeu de données RNM sur data.gouv.fr ne donnent d'export direct
exploitable dans le délai). On construit donc une base simulée, **toujours
marquée `source_type = simule`**, jamais présentée comme réelle — méthode
acceptée par Hakim (voir le contexte MD5, section 11.4).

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
  fournisseur. Marqué `reel` quand calé sur un prix vérifié (Transgourmet
  crème, Metro œufs/sucre, Back Europ/Gabopla beurre — voir `SOURCES_PRIX.md`
  et les documents fictifs du #27), `estime` sinon (fourchette plausible,
  cohérente avec les fournisseurs `reel` du même type — spécialiste vs
  généraliste). Le détail est dans `NIVEAUX_FOURNISSEURS` du script.
- **`tendance_marche(mois)`** : un index relatif (1.0 = niveau de décembre
  2026), **différent par produit et honnêtement limité par les sources
  disponibles** :
  - **Sucre** : déclin linéaire de 1,25 à 1,00, qui reprend le seul fait
    macro documenté (pic UE > 800 €/t en 2023, 503 €/t en septembre 2026,
    `SOURCES_PRIX.md`).
  - **Farine** : suit l'indice INSEE 011814700 (base 100 = moyenne 2025,
    94,66 en novembre 2026) — une vraie série, mais qui mesure la
    consommation de farine en général, pas spécifiquement la T55
    professionnelle (approximation déjà signalée dans `FORMAT_DONNEES.md`).
  - **Beurre de tourage** : **pas de tendance de marché indépendante**. Le
    RNM ne cote que la plaquette 250 g (format de détail, prix différent du
    beurre professionnel de tourage — l'erreur que Jane avait repérée sur la
    PR #35). Index plat : le niveau vient uniquement des fournisseurs.
  - **Crème** : index plat avec un pic saisonnier de +3 % en
    novembre-décembre (pâtisserie de fin d'année) — **hypothèse documentée,
    pas une mesure**.
  - **Œufs** : index plat avec un pic saisonnier de +4 % en mars-avril
    (Pâques) — **hypothèse documentée, pas une mesure**.
- **`écart ±1,5 %`** : un bruit déterministe (fonction de hachage du
  fournisseur, du produit et du mois), pas un vrai aléa — le script est
  reproductible à l'identique à chaque exécution.

## Limites à annoncer avec l'argument commercial

- Le beurre de tourage n'a aucune tendance de marché publique : seule la
  dispersion entre fournisseurs est réelle, pas l'évolution dans le temps.
- Les niveaux "estimés" (Back Europ, Gabopla, Ducreux, et les fournisseurs
  sans prix réel par produit) sont des hypothèses plausibles, pas des prix
  vérifiés — à remplacer dès que de vraies factures ou devis sont disponibles.
- Les pics saisonniers (crème, œufs) sont des hypothèses de bon sens, pas des
  données mesurées.

## Résultat (vérifié)

Sur le beurre de tourage, l'écart entre le meilleur fournisseur et le
fournisseur moyen sur 24 mois est d'environ **4 %** — du même ordre de
grandeur que l'exemple de Hakim (5 %), sans être calé artificiellement dessus.

## Regénérer

```bash
source .venv/bin/activate
python data/scripts/construire_prix_simules.py
```
