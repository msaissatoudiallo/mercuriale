# Mercuriale : les données du boulanger et le RGPD (ticket #24)

*Équipe MD5, 17/12/2026, mis à jour le 18/12/2026 après la mise en ligne. Pour l'équipe
CMO (page de confidentialité, section Responsible AI de DevPost) et pour l'équipe
technique. Ce document décrit des choix techniques. Il ne remplace pas l'avis d'un juriste.*

## En bref

- Mercuriale lit les **factures et les devis** que le boulanger lui envoie. Ces documents
  contiennent surtout des données d'entreprise, mais parfois aussi des **données
  personnelles** : le nom d'un artisan en entreprise individuelle, d'un commercial ou
  d'un livreur. **Le RGPD s'applique donc.**
- Les écrans, le serveur et la base sont **hébergés en Europe** (Francfort pour Render,
  Paris pour Supabase). Ces deux prestataires sont des **sociétés américaines** :
  leurs contrats autorisent des transferts hors de l'Union (support, sous-traitants), et
  le Cloud Act s'applique (voir plus bas).
- Le document est envoyé à une **IA pour être lu** : **Gemini, de Google**, choisi après
  le comparatif (#23). Le document part alors **aux États-Unis**. **Réserve importante** :
  la démo utilise l'offre gratuite de Gemini, que les conditions de Google interdisent
  pour des utilisateurs européens. Avant toute mise en service réelle, il faut passer à
  une offre payante (section 3).
- **La photo ou le PDF n'est jamais enregistré** : il reste en mémoire le temps de la
  lecture, puis disparaît. Seules les lignes lues et les prix validés sont gardés.
  La photo peut être revue sur l'écran **Valider**, mais seulement dans le navigateur
  de la personne qui vient de l'envoyer, tant que la page reste ouverte et jusqu'à la
  validation ou au refus (20 photos au plus) : rien n'est envoyé ni gardé côté serveur
  pour cela (#74).
- **Pas encore de connexion** : la démo n'a qu'une boulangerie, sans compte ni mot de
  passe. C'est acceptable avec des données fictives, pas pour de vrais clients
  (section 6).
- **Le boulanger garde la main** : aucun prix n'est enregistré sans sa validation, et
  rien n'est envoyé à un fournisseur à sa place.

## 1. Les données traitées

| Donnée | D'où elle vient | Personnelle ? |
|---|---|---|
| Photo ou PDF de la facture ou du devis | envoyé par le boulanger, **jamais enregistré** | **parfois** : nom, adresse, téléphone d'un artisan, d'un contact ou d'un livreur |
| Lignes lues par l'IA (fournisseur, numéro, date, produit, quantité, prix) | lecture du document | non, en général. Le nom du fournisseur peut être celui d'une personne |
| Nom et coordonnées des fournisseurs (e-mail, téléphone, contact) | documents et saisie du boulanger | **oui** quand il s'agit d'une personne (commercial, entreprise individuelle) |
| Compte de la boulangerie (nom, e-mail) | **prévu** : la démo n'a pas encore de comptes | **oui** : l'e-mail du gérant |
| Décisions du boulanger (Négocier, Changer, Garder) | l'application | non |
| Tendances du marché (indices INSEE) | source publique, sans clé | non |

Mercuriale ne traite **ni données bancaires, ni données sensibles** au sens du RGPD
(santé, opinions…).

## 2. Le circuit des données

```mermaid
flowchart LR
    B["Boulanger<br/>(téléphone ou PC)"] -->|photo ou PDF| A["Écrans Vue.js<br/>Render, Francfort"]
    A --> S["Serveur FastAPI<br/>Render, Francfort"]
    S -->|"document à lire"| IA["Gemini (Google)<br/>États-Unis"]
    IA -->|"lignes lues (JSON)"| S
    S -->|"lignes lues, en attente"| DB[("Supabase<br/>Paris")]
    S -->|"lignes à valider"| A
    A -->|"le boulanger corrige et valide"| S
    S -->|"prix validés, alertes"| DB
    INSEE["INSEE<br/>indices publics"] -->|"tendances du marché"| S
```

1. Le boulanger envoie une photo ou un PDF par le bouton **Facture** ou **Devis**.
2. Le serveur garde le fichier **en mémoire seulement**, le temps de la lecture. Il ne
   l'écrit ni sur le disque, ni dans la base. Après la lecture, ou si le serveur
   redémarre, le fichier disparaît. Pour comparer avec ce qui a été lu, l'écran
   **Valider** montre la photo à partir de la copie restée dans le navigateur de la
   personne qui vient de l'envoyer, tant que la page reste ouverte et jusqu'à la
   validation ou au refus ; le navigateur garde au plus les 20 dernières (#74). Sur un
   autre appareil ou après un rechargement, il n'y a plus de photo : l'écran invite à
   comparer avec la facture papier.
3. Le serveur envoie le document à **Gemini**, qui renvoie les lignes lues. C'est la
   seule étape où le document sort de l'infrastructure européenne : il est traité aux
   États-Unis.
4. Les lignes lues attendent dans la base, au statut « en attente ». Le boulanger les
   **vérifie, corrige et valide**, ou refuse le document.
5. C'est seulement à la validation que les prix sont enregistrés.
6. Les calculs (prix au kilo, hausses, comparaisons) sont faits **par le code, sur notre
   serveur**. L'IA rédige le texte des alertes, puis le code vérifie que chaque chiffre
   est juste.

Les écrans ne parlent **jamais directement** à la base : seul le serveur y accède.

## 3. Les prestataires (sous-traitants)

| Prestataire | Rôle | Société | Lieu de traitement | Accord de traitement (DPA) |
|---|---|---|---|---|
| **Render** | héberge les écrans et le serveur | américaine | **Francfort** (région choisie à la création, non modifiable ensuite). Le DPA autorise des transferts hors de l'Union, encadrés par des clauses contractuelles types, et des sous-traitants listés sur render.com/trust | oui ([render.com/dpa](https://render.com/dpa)), en complément des conditions d'utilisation. Certifié Data Privacy Framework UE–États-Unis depuis février 2025. Application à l'offre gratuite : à confirmer |
| **Supabase** | base de données (aucun fichier n'y est stocké) | américaine | **Paris** (région choisie à la création du projet, #22) : la base et ses sauvegardes y sont stockées. Journaux, exports et sous-traitants peuvent sortir de cette région | oui ([DPA Supabase](https://supabase.com/legal/customer-resources/data-processing-addendum)), en complément des conditions d'utilisation, avec clauses contractuelles types |
| **Gemini** (Google) | lit les documents | américaine | **États-Unis**, ou tout pays où Google a des installations | oui, sur l'offre payante. Google est certifié Data Privacy Framework UE–États-Unis |

### Le fournisseur d'IA retenu : Gemini, avec une réserve

Mercuriale utilise **sa propre clé d'API** : le boulanger n'en saisit aucune. C'est donc
Mercuriale qui accepte les conditions et le DPA du fournisseur d'IA.

**Le choix (#23, détails dans `docs/BENCHMARK_IA.md`)** : Gemini (`gemini-3.8-flash`) est
le seul des trois qui fonctionne aujourd'hui. Sur les documents de test, il a lu
**tous les prix justes** (24 lignes sur 24). Groq n'a plus de modèle capable de lire une
image, et Mistral exige une carte bancaire avant tout essai.

**Depuis la mise en ligne (18/12)** : `gemini-3.8-flash` a été souvent saturé. Le serveur
utilise donc `gemini-3.5-flash-lite` en principal (114 prix justes sur 114 sur le jeu de
test des CMO, mesure de Melvyn), et passe à `gemini-3.6-flash` puis `gemini-3.8-flash`
si le premier est saturé ou limité. Ce sont tous des modèles Gemini : les conditions,
le lieu de traitement et la réserve ci-dessous sont les mêmes.

**La réserve** : la démo utilise l'**offre gratuite** de Gemini. Or les conditions de
Google (« Gemini API Additional Terms of Service », en vigueur depuis le 23/03/2026,
section « Use Restrictions ») l'interdisent pour une application proposée à des
utilisateurs européens : « You may use only Paid Services when making API Clients
available to users in the European Economic Area, Switzerland, or the United Kingdom ».
**Pour de vrais clients, l'offre payante est donc obligatoire.** Sur l'offre payante,
Google traite les documents selon son DPA, le « Data Processing Addendum for Products
Where Google is a Data Processor » (<https://business.safety.google/processorterms/>).
Pour la démo, on limite le risque :
- **seuls des documents fictifs** sont envoyés : aucune donnée personnelle réelle ;
- la réserve est **écrite ici et doit figurer dans le rendu**, sans présenter Gemini
  gratuit comme une solution conforme.

**Avant toute mise en service réelle**, il faut passer à une offre payante :
- **Gemini payant** : lecture déjà mesurée, conforme aux conditions, sans limite de
  20 requêtes par jour, et Google n'entraîne pas ses modèles sur les données. Les
  documents partent toujours aux États-Unis ;
- **ou Mistral payant** : société française, traitement en Europe, à condition de
  désactiver l'entraînement. Sa qualité de lecture reste à mesurer.

L'architecture du code permet de changer de fournisseur par un simple réglage.

Comparaison des trois options, vérifiée le 17/12/2026 (citations dans le ticket #23) :

| | Gemini (Google) | Groq | Mistral |
|---|---|---|---|
| Société | américaine | américaine | **française** |
| Lieu de traitement | États-Unis ou tout pays où Google a des installations | États-Unis (Google Cloud), aucun traitement documenté dans l'Union | **Union européenne** par défaut pour le stockage. Le point d'accès européen (`api.eu.mistral.ai`) fixe aussi le traitement dans l'Union ; son accès sur l'offre gratuite reste à vérifier |
| Offre gratuite utilisable ? | **Non** : « You may use only Paid Services when making API Clients available to users in the European Economic Area » | oui | oui |
| Entraînement sur nos données | non sur l'offre payante | **non** (contrat GroqCloud) | **oui par défaut** sur le gratuit (« we may use your data (input and output) to train our artificial intelligence models »), **désactivable** dans les réglages |
| Conservation | journaux « for a limited period of time » contre les abus, sans durée précise | rien par défaut, jusqu'à 30 jours pour enquêter sur un abus | **non confirmée** |
| Transfert hors UE | oui. Google est certifié Data Privacy Framework | oui. D'après une source non officielle, pas de certification Data Privacy Framework : les transferts reposent sur des clauses contractuelles types | non, avec le point d'accès européen |
| Résultat du comparatif (#23) | **24 prix justes sur 24**, 43 s par document, 20 requêtes par jour en gratuit | non testable : plus de modèle qui lit les images | non testable : carte bancaire exigée |

## 4. Le Cloud Act

Render et Supabase sont des sociétés américaines. Même quand les serveurs sont en
Europe, le **Cloud Act** permet à la justice américaine de leur demander l'accès aux
données qu'elles hébergent. Un serveur à Francfort ne supprime donc pas ce risque.

- **Pour la démonstration**, on garde Render et Supabase : gratuits, en Europe, et déjà
  en place.
- **Pour la suite**, un hébergeur européen (par exemple OVHcloud ou Scaleway, sociétés
  françaises) supprimerait ce risque, avec une base PostgreSQL hébergée chez lui. C'est
  un changement d'hébergement, pas de code.

## 5. Combien de temps on garde les données

| Donnée | Durée proposée |
|---|---|
| Photo ou PDF envoyé | **jamais enregistré** : en mémoire le temps de la lecture seulement. L'aperçu de l'écran Valider reste dans le navigateur de la personne qui l'a envoyé, tant que la page est ouverte et jusqu'à la validation ou au refus (20 photos au plus) |
| Lignes lues avant validation | jusqu'à la validation ou au refus. **À ajouter** : une durée maximale (par exemple 7 jours), car aujourd'hui un document en attente n'expire pas |
| Lignes lues d'un document refusé (ou doublon) | gardées dans le document refusé. **À ajouter** : les effacer après quelques jours |
| Prix validés, alertes et décisions | tant que la boulangerie est cliente, **effacés à la fermeture du compte** |
| Compte de la boulangerie | tant qu'elle est cliente |
| Données chez le fournisseur d'IA | selon ses conditions (voir le tableau plus haut) |

**Mercuriale n'est pas un archivage comptable.** Le Code de commerce (article L123-22)
oblige le boulanger à conserver ses factures **dix ans**. Cette obligation pèse sur lui,
pas sur Mercuriale : comme le fichier n'est jamais enregistré, le boulanger doit
garder l'original. L'application le dit : l'écran Valider rappelle que « Mercuriale ne
garde pas vos photos après la lecture », et l'Historique affiche « Mercuriale garde les
prix, pas les factures : conservez vos originaux 10 ans (obligation légale) » (#79).

## 6. La sécurité

- **Aucune clé dans le code ni sur GitHub.** Les clés vivent dans le fichier `.env`,
  ignoré par Git, et dans les variables de l'hébergeur.
- **La base est fermée** : protection RLS activée sur toutes les tables. Seul notre
  serveur lit et écrit, avec une clé gardée côté serveur.
- **Chaque boulangerie ne voit que ses données** : chaque table est liée à une
  boulangerie, et chaque requête du serveur filtre sur elle.
- **Aucun fichier n'est enregistré** : ni sur le serveur, ni dans la base.
- **Les données de démonstration sont fictives** et marquées comme telles.

**Limite importante de la démo : il n'y a pas encore de connexion.** L'API est
publique : toute personne qui connaît son adresse peut envoyer un document, ou lire les
prix et les alertes de la boulangerie de démonstration. C'est acceptable avec des
données fictives. **Avant d'accueillir de vrais boulangers, il faut des comptes**
(connexion par boulangerie), et que chaque appel au serveur vérifie qui le fait.

**En cas de fuite de données** (accès non autorisé, perte, divulgation) :
- pour les factures et les devis, Mercuriale est sous-traitant : il **prévient la
  boulangerie concernée dans les meilleurs délais** (article 33.2 du RGPD). C'est
  ensuite à la boulangerie, responsable de traitement, de prévenir la CNIL si besoin ;
- pour les comptes, Mercuriale est responsable de traitement : il **prévient la CNIL
  dans les 72 heures** si la fuite présente un risque pour les personnes
  (article 33.1), et les personnes elles-mêmes si le risque est élevé (article 34).

## 7. Les droits du boulanger

Le boulanger peut demander à **consulter, corriger ou supprimer** ses données. Il les
corrige déjà lui-même avant chaque validation. Pour la démonstration, la suppression
se fait sur demande. Un bouton « supprimer mon compte et mes données » est une évolution
à prévoir.

### Qui est responsable de quoi

D'après la CNIL, un organisme qui traite des données « pour le compte d'un responsable
de traitement » est son **sous-traitant**, même avec une solution « clé en main ».

| Données | Rôle de Mercuriale | Ce que ça implique |
|---|---|---|
| Factures et devis du boulanger | **sous-traitant** (article 28 du RGPD) : le boulanger est responsable de traitement | un contrat qui reprend les mentions de l'article 28 (dans les conditions d'utilisation), l'accord du client pour les sous-traitants (Render, Supabase, IA), et un registre des traitements faits pour ses clients (article 30.2) |
| Compte de la boulangerie (e-mail) | **responsable de traitement** | informer le boulanger (page de confidentialité) |
| Tout usage pour nos propres besoins (par exemple comparer les prix entre boulangeries) | **responsable de traitement** | une base légale et une information propres. Non prévu aujourd'hui |

**Analyse d'impact (AIPD)** : probablement pas obligatoire. Le traitement contient peu
de données personnelles, sans notation ni surveillance des personnes. C'est une
évaluation de l'équipe, à faire confirmer d'après les critères de la CNIL.

**Délégué à la protection des données (DPO)** : probablement pas obligatoire
(article 37). Mercuriale ne fait ni suivi régulier et systématique de personnes à grande
échelle, ni traitement de données sensibles à grande échelle. À confirmer avec le juriste.

**Cookies** : pas de bandeau nécessaire aujourd'hui. Le site n'a aucun traceur ni outil
de mesure d'audience, ne dépose aucun cookie et n'utilise pas le stockage du
navigateur. Les polices sont intégrées au site (paquets `@fontsource`), sans appel à
Google Fonts. À revérifier si un outil de mesure d'audience est ajouté.

**Projet étudiant** : il faudra déterminer quelle personne morale porte Mercuriale.
C'est elle qui accepte les DPA et qui est responsable de traitement.

## 8. Le règlement européen sur l'IA (AI Act)

Lire des factures et préparer un message de négociation ne fait pas partie des usages
« à haut risque » listés par l'AI Act. Mercuriale relève du **risque minimal**.
Deux obligations s'appliquent quand même :

- **la transparence** (article 50, applicable depuis le 2 août 2026) : l'application dit
  clairement que la lecture des documents et la rédaction des messages sont faites par
  une IA (#79). L'écran Valider commence par « Lu par une IA : … ». Le brouillon de
  message de négociation est marqué « Brouillon rédigé automatiquement (IA) : les
  chiffres sont vérifiés par Mercuriale. Relisez-le avant d'envoyer. »
  (« automatiquement », car un texte modèle remplace l'IA quand elle est saturée), par
  prudence, même si l'application de l'article 50 à ce cas n'est pas tranchée ;
- **la maîtrise de l'IA** par l'équipe qui la met en œuvre.

Les garanties prévues :
- l'IA **lit et rédige**, mais **ne calcule jamais** : tous les chiffres viennent du code,
  qui vérifie aussi ceux du texte rédigé ;
- le boulanger **valide** chaque document : aucun prix n'est enregistré avant ;
- **rien n'est envoyé** aux fournisseurs : le message de négociation est un brouillon
  que le boulanger envoie lui-même.

## 9. Ce qui reste à faire

| Action | Qui | Quand |
|---|---|---|
| Écrire dans le rendu que la démo utilise Gemini gratuit, non conforme pour l'Europe, avec des documents fictifs | CMO | vendredi |
| Choisir l'offre payante (Gemini ou Mistral) et mesurer la lecture de Mistral | CMO, avec l'équipe | avant la mise en service réelle |
| Si Mistral : désactiver l'entraînement et utiliser le point d'accès européen | Melvyn | à la configuration |
| Afficher dans l'application que la lecture est faite par une IA, et marquer le brouillon de négociation « rédigé automatiquement (IA) » (AI Act, article 50) | Aïssatou (écrans) | fait le 18/12 (#79) |
| Rappeler au boulanger de garder ses factures originales (obligation de 10 ans, L123-22) | Aïssatou (écrans) | fait le 18/12 (#79) |
| Ajouter des comptes : connexion par boulangerie, et vérification de chaque appel au serveur | équipe technique | avant la mise en service réelle |
| Fixer une durée maximale pour les documents en attente ou refusés, puis les effacer | serveur | avant la mise en service réelle |
| Créer la société qui porte Mercuriale : c'est elle qui signe les DPA avec les boulangers et les prestataires | CMO | avant la mise en service réelle |
| Souscrire l'offre payante de l'IA (Gemini, ou Mistral pour un traitement en Europe) | CMO, avec l'équipe | avant la mise en service réelle |
| Accepter les DPA de Google (offre payante), de Render et de Supabase | la société qui porte Mercuriale | avant la mise en service réelle |
| Finaliser les documents du kit RGPD (`docs/RGPD_KIT.md`) et les faire relire par un juriste | CMO, avec un juriste | avant la mise en service réelle |
| Rédiger la page de confidentialité à partir de ce document (mentions ci-dessous) | CMO | vendredi |
| Confirmer : conservation chez Mistral, DPA de Render et de Mistral sur les offres gratuites, accès au point d'accès européen de Mistral en gratuit | équipe | avant la mise en service réelle |

### Ce que doit contenir la page de confidentialité

D'après l'article 13 du RGPD, à vérifier sur le texte officiel
([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)) :

- l'identité et le contact du responsable de traitement ;
- les finalités (lire les factures et les devis, comparer les prix, alerter) et la base
  légale (le contrat avec le boulanger) ;
- les destinataires : Render, Supabase et Google (Gemini) ;
- les transferts hors de l'Union et leurs garanties (clauses contractuelles types,
  Data Privacy Framework) ;
- les durées de conservation (section 5) ;
- les droits : accès, rectification, effacement, opposition, portabilité ;
- le droit de saisir la CNIL ;
- l'usage d'une IA, et le fait qu'aucune décision n'est prise automatiquement : le
  boulanger valide et décide toujours.

## Sources

- Render, accord de traitement : <https://render.com/dpa>
- Render, certification Data Privacy Framework :
  <https://render.com/changelog/render-achieves-certification-under-the-eu-us-data-privacy-framework>
- Supabase, accord de traitement :
  <https://supabase.com/legal/customer-resources/data-processing-addendum>
- Supabase, RGPD et régions : <https://supabase.com/docs/guides/security/gdpr-compliance>
- Mistral, entraînement sur les données :
  <https://help.mistral.ai/en/articles/347617-do-you-use-my-user-data-to-train-your-models>
- Mistral, lieu de stockage :
  <https://help.mistral.ai/en/articles/347629-where-do-you-store-my-data-or-my-organization-s-data>
- CNIL, responsable de traitement et sous-traitant :
  <https://cnil.fr/fr/responsable-de-traitement-et-sous-traitant-6-bonnes-pratiques-pour-respecter-les-donnees>
- CNIL, analyse d'impact (AIPD) :
  <https://www.cnil.fr/fr/ce-quil-faut-savoir-sur-lanalyse-dimpact-relative-la-protection-des-donnees-aipd>
- Code de commerce, article L123-22 (conservation 10 ans) :
  <https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006219327/>
- Commission européenne, transparence (article 50 de l'AI Act) :
  <https://digital-strategy.ec.europa.eu/en/faqs/transparency-obligations-under-article-50-ai-act>
- Mistral, inférence régionale (point d'accès européen) :
  <https://docs.mistral.ai/inference/regional-inference>
- Conditions de l'API Gemini : <https://ai.google.dev/gemini-api/terms>
- Contrat GroqCloud : <https://console.groq.com/docs/legal/services-agreement>
- Commission européenne, cadre de l'AI Act :
  <https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai>
- Recherches détaillées sur Gemini, Groq et Mistral : ticket #23 du dépôt.
- Comparatif des modèles : `docs/BENCHMARK_IA.md` (#23).
