# Référence

Démo d'origine des CMO et documents de test fictifs, ajoutés avec l'accord de l'équipe CMO (Kevin, 16/12/2026).

Source : https://github.com/kevin91420/mercuriale

## Contenu

| Fichier | À quoi il sert |
|---|---|
| `index.html` | la démo des CMO : modèle pour nos écrans (#21) |
| `documents-test/photo-facture-01.jpeg` à `10.jpeg` | 10 photos de factures fictives, pour tester la lecture par l'IA (#18, #23) |
| `documents-test/M1_tarif_Cash-Pro-Nord.pdf` | tarif fournisseur fictif (PDF) |
| `documents-test/M2_tarif_Minoterie-Dupre.pdf` | tarif fournisseur fictif (PDF) |
| `documents-test/M2bis_doublon_Minoterie-Dupre.pdf` | copie exacte du M2, pour tester la détection des doublons |

Tous ces documents sont **fictifs** : ils ont été créés par l'équipe CMO pour la démonstration.

## Version de `index.html`

C'est `mini-app/index.html` du dépôt des CMO, commit `a592699` du 17/12/2026 (identique à https://mercuriale-demo.vercel.app à cette date).
Seul changement : l'adresse de leur serveur n8n est remplacée par `VOTRE-INSTANCE`.

## Correspondance avec les factures T01 à T10 des CMO

Les CMO rangent leurs bonnes réponses par numéro T01 à T10. Nos photos n'ont pas le même ordre :

| Notre photo | Chez les CMO | Facture | À savoir |
|---|---|---|---|
| `photo-facture-01` | T08 | Leduc F-2026-1240 | |
| `photo-facture-02` | T05 | Leduc F-2026-1228 | |
| `photo-facture-03` | T06 | Leduc F-2026-1228 | doublon de T05 (même fichier que la photo 02) |
| `photo-facture-04` | T03 | Leduc F-2026-1215 | |
| `photo-facture-05` | T02 | Moulin de la Vallée MV-2026-0412 | |
| `photo-facture-06` | T01 | Leduc F-2026-1201 | |
| `photo-facture-07` | T04 | Moulin de la Vallée MV-2026-0431 | |
| `photo-facture-08` | T07 | Moulin de la Vallée MV-2026-0450 | |
| `photo-facture-09` | T09 | Leduc F-2026-1252 | photo floue |
| `photo-facture-10` | T10 | Moulin de la Vallée MV-2026-0466 | |

Nos photos sont en JPEG parce qu'elles ont été reçues par WhatsApp. Les originaux des CMO sont en PNG.

## Sécurité

Vérifié avant l'ajout : aucune clé d'accès dans ces fichiers.

Le tableur des bonnes réponses des CMO (`Verite_terrain_et_resultats.xlsx`) n'est volontairement **pas** ici : il contient une ancienne clé, désactivée.
