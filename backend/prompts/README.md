# Prompts des agents IA

Les consignes envoyées à l'IA vivent ici, dans des fichiers texte, **jamais dans le code Python** (règle de Hakim, ticket #18). On peut ainsi les relire, les comparer et les améliorer sans toucher au code.

| Fichier | Agent | Rôle |
|---|---|---|
| `lecture_systeme.txt` | lecture des documents (#18) | le rôle de l'IA : un lecteur qui recopie, ne calcule jamais et répond en JSON |
| `lecture_document.txt` | lecture des documents (#18) | la consigne : le format JSON attendu et les règles de lecture |
| `redaction_systeme.txt` | rédaction des alertes (#31) | le rôle de l'IA : rédiger en français simple, sans calculer |
| `redaction_alertes.txt` | rédaction des alertes (#31) | la consigne : la phrase de l'alerte, les doutes et le message de négociation. Repris du nœud « 8 · Rédaction des alertes » des CMO |

## D'où vient le prompt de lecture

Il reprend le prompt du nœud « 2 · Lecture du document (Gemini) » du workflow n8n des CMO, qui a fait ses preuves sur leurs factures de test. Mêmes champs, mêmes règles : le module `calculs.py` (#20), repris du même workflow, comprend donc directement la réponse.

Un seul ajout : le champ `type_document_lu` (facture, devis ou autre). Il sert à refuser un document envoyé dans la mauvaise entrée du Scanner (deux entrées Facture et Devis, décision du call CMO du 16/12).

## Les variables

Les mots qui commencent par `$` sont remplacés par l'agent avant l'envoi :

| Variable | Remplacée par |
|---|---|
| `$type_annonce` | le bouton utilisé par le boulanger : facture ou devis |
| `$fournisseur_saisi` | le fournisseur indiqué par le boulanger, ou « non précisé » |
| `$produits_connus` | les noms de produits déjà connus de la boulangerie, pour que l'IA réutilise le même nom d'une facture à l'autre |
| `$alertes` | les alertes calculées par le code (#31), en JSON, sans les coordonnées du fournisseur |
| `$nom_boulangerie` | le nom qui signe le message de négociation (#31) |

Choix : le symbole `$` (module `string.Template` de Python) plutôt que les accolades `{...}`, car le prompt contient un exemple JSON plein d'accolades.
