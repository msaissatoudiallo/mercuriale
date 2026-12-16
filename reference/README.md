# Référence

Démo d'origine des CMO et documents de test fictifs, ajoutés avec l'accord de l'équipe CMO (Call du 16/12/2026).

Source : https://github.com/kevin91420/mercuriale

## Contenu

| Fichier | À quoi il sert |
|---|---|
| `index.html` | la démo des CMO : modèle pour nos écrans (#8) |
| `documents-test/photo-facture-01.jpeg` à `10.jpeg` | 10 photos de factures fictives, pour tester la lecture par l'IA (#18, #23) |
| `documents-test/M1_tarif_Cash-Pro-Nord.pdf` | tarif fournisseur fictif (PDF) |
| `documents-test/M2_tarif_Minoterie-Dupre.pdf` | tarif fournisseur fictif (PDF) |
| `documents-test/M2bis_doublon_Minoterie-Dupre.pdf` | copie exacte du M2, pour tester la détection des doublons |

Tous ces documents sont **fictifs** : ils ont été créés par l'équipe CMO pour la démonstration.

Les photos 02 et 03 sont identiques (même fichier envoyé deux fois) : utile aussi pour tester les doublons.

Vérifié avant l'ajout : aucune clé d'accès dans ces fichiers. Les adresses n8n de `index.html` sont des exemples (`VOTRE-INSTANCE`).

Le tableur des bonnes réponses des CMO (`Verite_terrain_et_resultats.xlsx`) n'est volontairement **pas** ici : il contient une ancienne clé, désactivée.
