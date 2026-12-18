# Mercuriale : kit RGPD pour de vrais clients (ticket #24)

*Équipe MD5, 18/12/2026, à la demande de Melvyn. Pour l'équipe CMO et la future société
qui portera Mercuriale.*

> **Ce sont des modèles de travail, pas des documents prêts à signer.** Ils reprennent les
> obligations du RGPD et l'état réel de l'application au 18/12/2026. Avant le premier vrai
> client, ils doivent être **complétés** (tout ce qui est entre [crochets]) et **relus par
> un juriste**. Le contexte (circuit des données, prestataires, durées) est dans
> [RGPD.md](RGPD.md).

**Qui est qui.** Pour les factures et les devis, **le boulanger est responsable de
traitement** et **Mercuriale est son sous-traitant** (article 28). Pour ses propres
données (comptes des boulangers, prospects), **Mercuriale est responsable de traitement**.

| # | Document | Article du RGPD | Pour qui |
|---|---|---|---|
| 1 | Accord de sous-traitance (DPA) Mercuriale ↔ boulanger | 28.3 | chaque boulanger client |
| 2 | Annexe sécurité du DPA | 28.3.c et 32 | chaque boulanger client |
| 3 | Liste des sous-traitants ultérieurs | 28.2 et 28.4 | chaque boulanger client |
| 4 | Registre comme sous-traitant | 30.2 | interne, à montrer à la CNIL |
| 5 | Registre comme responsable de traitement | 30.1 | interne, à montrer à la CNIL |
| 6 | Procédure des demandes de droits | 28.3.e et 12 | interne |
| 7 | Procédure en cas de fuite, et registre des violations | 33.2 et 33.5 | interne |
| 8 | Politique de confidentialité | 13 | publique, sur le site |
| 9 | Évaluation « AIPD non nécessaire » | 35 | interne |
| 10 | Mentions légales, CGU / CGV | LCEN ; droit des contrats | publique, sur le site |

Pas de DPO ni de bandeau cookies : voir [RGPD.md](RGPD.md), section 7.

---

## 1. Accord de sous-traitance (DPA) Mercuriale ↔ boulanger

*Annexe des conditions générales (document 10). L'article 28.3 impose son contenu.*

**Parties.** [Boulangerie, forme, SIREN, adresse], **responsable de traitement**, et
[Société Mercuriale, forme, SIREN, adresse], **sous-traitant**.

| Rubrique | Contenu |
|---|---|
| Objet | Lire les factures et devis de fournisseurs envoyés par le boulanger, en extraire les prix, les comparer et l'alerter des hausses |
| Durée | Celle de l'abonnement au service |
| Nature des opérations | Réception du fichier, lecture par une IA, enregistrement des lignes validées par le boulanger, calculs (comparaison à l'historique, aux devis et aux indices publics de l'INSEE), affichage, suivi des décisions de négociation du boulanger (choix, date d'envoi de son message) |
| Données | Contenu des factures et devis : nom, adresse, téléphone, e-mail d'un fournisseur ou de son contact lorsqu'il s'agit d'une personne ; produits, quantités, prix |
| Personnes concernées | Fournisseurs en entreprise individuelle, commerciaux et contacts des fournisseurs, livreurs |
| Données exclues | Aucune donnée sensible ni bancaire n'est attendue. Le boulanger s'engage à ne pas en envoyer |

**Engagements de Mercuriale** (article 28.3, a à h) :
- a. ne traiter les données **que sur instruction documentée** du boulanger : ce contrat et
  l'utilisation de l'application ;
- b. imposer la **confidentialité** aux personnes qui ont accès aux données ;
- c. appliquer les **mesures de sécurité** de l'annexe (document 2) ;
- d. ne recourir qu'aux **sous-traitants ultérieurs** de la liste (document 3), en prévenant le
  boulanger de tout changement, qui peut s'y opposer ;
- e. **aider le boulanger à répondre** aux demandes d'accès, de rectification et
  d'effacement (document 6) ;
- f. l'aider pour la sécurité, les **fuites de données** (document 7) et une éventuelle
  analyse d'impact ;
- g. en fin de contrat, **supprimer ou restituer** les données, au choix du boulanger, sous
  [30] jours. Mercuriale ne garde pas les photos : la restitution porte sur les prix et les
  décisions, au format [CSV] ;
- h. fournir les informations nécessaires pour **démontrer** le respect de ces engagements,
  et permettre des audits.

Mercuriale **ne conserve pas d'archive comptable** : le boulanger garde ses factures
originales pendant 10 ans (Code de commerce, L123-22).

## 2. Annexe sécurité du DPA

| Mesure | État au 18/12/2026 |
|---|---|
| Connexions chiffrées (HTTPS) entre les écrans, le serveur, la base et l'IA | en place |
| Aucune clé dans le code : clés dans les variables de l'hébergeur et un `.env` jamais envoyé sur GitHub | en place |
| Base fermée : sécurité par ligne (RLS) sur les 8 tables, aucun accès public ; seul le serveur y accède | en place |
| Chaque requête du serveur filtre sur la boulangerie | en place |
| **Aucune photo ni PDF gardé sur le serveur** : le fichier reste en mémoire le temps de la lecture | en place |
| Pour vérifier la lecture, la photo peut être revue sur l'écran Valider, **seulement dans le navigateur** de la personne qui vient de l'envoyer, tant que la page reste ouverte et jusqu'à la validation ou au refus (20 photos au plus) ; rien n'est envoyé ni gardé côté serveur pour cela | en place (#74) |
| Hébergement en Europe : Render à Francfort, Supabase à Paris | en place |
| Calculs faits par du code testé (148 tests), chiffres rédigés par l'IA vérifiés par le code | en place |
| **Comptes et connexion** : chaque appel au serveur vérifie qui le fait | **à faire, bloquant** |
| Effacement des documents en attente ou refusés après [7] jours | à faire |
| Double authentification sur les comptes GitHub, Render, Supabase et Google | à faire |
| Accès à la base de production limité aux personnes nommées : [noms] | à faire |
| Sauvegardes de la base et test de restauration | à vérifier selon l'offre Supabase |
| Chiffrement des données au repos | à confirmer dans la documentation sécurité de Supabase |
| Journal des accès et des erreurs du serveur, conservé [6 mois] | à faire |

## 3. Liste des sous-traitants ultérieurs

| Sous-traitant | Rôle | Lieu de traitement | Garanties |
|---|---|---|---|
| **Google** (Gemini, offre payante) | lit les documents | États-Unis, ou tout pays où Google a des installations | DPA « Data Processing Addendum for Products Where Google is a Data Processor » (<https://business.safety.google/processorterms/>) ; Data Privacy Framework UE–États-Unis |
| **Render** | héberge les écrans et le serveur | Francfort ; transferts possibles hors de l'Union (support, sous-traitants) | DPA <https://render.com/dpa> ; clauses contractuelles types ; Data Privacy Framework |
| **Supabase** | base de données | Paris ; journaux et sous-traitants possibles hors de cette région | DPA Supabase ; clauses contractuelles types |

L'INSEE n'est pas un sous-traitant : aucune donnée n'y est envoyée, le serveur lit seulement
des indices publics. Si Mistral remplace Gemini, cette liste change et les boulangers en sont
prévenus (article 28.2).

## 4. Registre comme sous-traitant (article 30.2)

L'exemption des entreprises de moins de 250 salariés **ne s'applique pas** : d'après la
CNIL, elle ne couvre pas les traitements non occasionnels, et Mercuriale traite des
documents en continu.

| Rubrique | Contenu |
|---|---|
| Sous-traitant | [Société Mercuriale], [adresse], contact RGPD : [rgpd@…] |
| Responsables de traitement | la liste des boulangeries clientes, avec leur contact : [tenue à jour] |
| Catégories de traitements | lecture des factures et devis ; enregistrement des prix validés ; calcul des hausses et des alertes ; rédaction d'un brouillon de message |
| Transferts hors de l'Union | vers Google (États-Unis) pour la lecture, garanti par le Data Privacy Framework ; transferts encadrés de Render et Supabase (document 3) |
| Mesures de sécurité | l'annexe sécurité (document 2) |

## 5. Registre comme responsable de traitement (article 30.1)

| Traitement | Finalité | Personnes | Données | Destinataires | Durée | Base légale |
|---|---|---|---|---|---|---|
| Comptes clients | donner accès au service, facturer | gérants des boulangeries | nom, e-mail, boulangerie | équipe Mercuriale, Render, Supabase | durée du contrat, puis [3 ans] pour la preuve | contrat |
| Facturation | facturer l'abonnement | gérants | coordonnées de facturation, factures | comptable [à nommer] | 10 ans (obligation comptable) | obligation légale |
| Prospects | présenter Mercuriale à des boulangers | boulangers contactés | nom, boulangerie, e-mail, téléphone | équipe commerciale | 3 ans après le dernier contact | intérêt légitime |
| Demandes RGPD | répondre aux demandes de droits | demandeurs | identité, demande, réponse | contact RGPD | [5 ans] | obligation légale |

Responsable : [Société Mercuriale], représentée par [nom], contact RGPD : [rgpd@…].

## 6. Procédure des demandes de droits

1. **Réception** à [rgpd@…], ou par le boulanger s'il reçoit la demande d'un de ses
   fournisseurs. Noter la date : la réponse est due **sous un mois** (article 12.3).
2. **Qui répond.** Pour les factures, c'est le boulanger (responsable) : Mercuriale lui
   transmet la demande sous [48 h] et l'aide. Pour les comptes, c'est Mercuriale.
3. **Vérifier l'identité** du demandeur, sans demander plus que nécessaire.
4. **Agir** dans la base, pour la seule boulangerie concernée :
   - accès : exporter les lignes où figure la personne ;
   - rectification : corriger le nom ou le contact du fournisseur ;
   - effacement : supprimer le contact ; les prix restent s'ils ne permettent plus
     d'identifier la personne.
5. **Répondre** par écrit et noter la demande au registre (document 5).

## 7. Procédure en cas de fuite, et registre des violations

1. **Constater et contenir** : changer les clés, couper l'accès en cause, garder les traces.
2. **Évaluer** : quelles données, quelles boulangeries, quel risque pour les personnes.
3. **Prévenir** :
   - pour les factures, **chaque boulangerie touchée, dans les meilleurs délais**
     (article 33.2). C'est elle qui décide de prévenir la CNIL ;
   - pour les comptes, **la CNIL sous 72 heures** si la fuite présente un risque
     (article 33.1), et les personnes si le risque est élevé (article 34).
4. **Noter toute violation au registre**, même sans notification (article 33.5) :

| Date | Description | Données et personnes touchées | Conséquences | Mesures prises | Notifications |
|---|---|---|---|---|---|
| [ ] | [ ] | [ ] | [ ] | [ ] | [boulangeries / CNIL / personnes, avec dates] |

## 8. Politique de confidentialité (article 13)

*Trame de la page publique. La liste complète des mentions est dans [RGPD.md](RGPD.md),
section 9.*

- **Qui sommes-nous** : [Société Mercuriale], [adresse]. Contact : [rgpd@…].
- **Vos données de compte** : nom, e-mail, boulangerie, pour vous donner accès au service et
  vous facturer (base légale : le contrat).
- **Vos factures et devis** : nous les traitons pour votre compte, comme sous-traitant,
  selon notre accord de sous-traitance. **La photo n'est jamais gardée**, seules les lignes
  que vous validez le sont.
- **Une IA lit vos documents** (Gemini, Google, aux États-Unis). Elle ne décide de rien :
  vous validez chaque prix, et aucun message n'est envoyé à vos fournisseurs à votre place.
- **Destinataires** : Google, Render, Supabase (document 3).
- **Transferts hors de l'Union** et leurs garanties (document 3).
- **Durées** : voir [RGPD.md](RGPD.md), section 5.
- **Vos droits** : accès, rectification, effacement, opposition, limitation, portabilité, à
  exercer à [rgpd@…] ; réclamation auprès de la CNIL (www.cnil.fr).
- **Cookies** : aucun.

## 9. Évaluation « AIPD non nécessaire » (article 35)

La CNIL retient 9 critères. Une analyse d'impact est en principe requise à partir de
**deux** critères remplis.

| Critère | Mercuriale | Rempli ? |
|---|---|---|
| Évaluation ou notation de personnes | non : on note des prix, pas des personnes | non |
| Décision automatique avec effet juridique | non : le boulanger valide et décide | non |
| Surveillance systématique | non | non |
| Données sensibles ou très personnelles | non | non |
| Traitement à grande échelle | non : quelques documents par boulangerie et par semaine | non |
| Croisement de données | non : chaque boulangerie seulement avec ses propres documents | non |
| Personnes vulnérables | non | non |
| Usage innovant d'une technologie | lecture par une IA | **oui, à retenir par prudence** |
| Exclusion d'un droit ou d'un contrat | non | non |

**Conclusion : un seul critère rempli, l'analyse d'impact n'est pas obligatoire.** Vérifier
aussi que le traitement ne figure pas dans la liste de la CNIL des traitements qui exigent
toujours une analyse d'impact. Refaire cette évaluation si l'usage change, par exemple pour
comparer les prix entre boulangeries. À dater et signer : [date], [nom].

## 10. Mentions légales, CGU / CGV

**Mentions légales** (loi pour la confiance dans l'économie numérique, n° 2004-575) :
- éditeur : [dénomination, forme, capital, siège, SIREN / RCS, TVA intracommunautaire],
  directeur de la publication [nom], contact [e-mail, téléphone] ;
- hébergeur : Render Services, Inc., [adresse à reprendre du site de Render].

**Conditions générales** (trame) :
- objet du service et ce qu'il ne fait pas : pas de conseil juridique ou comptable, pas
  d'envoi aux fournisseurs ;
- prix, facturation, durée, résiliation, réversibilité (export des prix en fin de contrat) ;
- **responsabilité si l'IA lit mal** : la lecture peut contenir des erreurs ; c'est pourquoi
  le boulanger vérifie et valide chaque ligne avant qu'elle soit comptée. Les alertes sont
  des aides à la décision : la décision et la négociation restent les siennes ;
- disponibilité du service, maintenance ;
- données : renvoi à l'accord de sous-traitance (document 1), qui fait partie du contrat.

## Sources

- RGPD (texte officiel) : <https://eur-lex.europa.eu/eli/reg/2016/679/oj>
- Conditions de l'API Gemini (en vigueur depuis le 23/03/2026) : <https://ai.google.dev/gemini-api/terms>
- DPA de Google : <https://business.safety.google/processorterms/>
- CNIL, registre des activités de traitement :
  <https://www.cnil.fr/fr/RGDP-le-registre-des-activites-de-traitement>
- CNIL, analyse d'impact (AIPD) :
  <https://www.cnil.fr/fr/ce-quil-faut-savoir-sur-lanalyse-dimpact-relative-la-protection-des-donnees-aipd>
- CNIL, responsable de traitement et sous-traitant :
  <https://cnil.fr/fr/responsable-de-traitement-et-sous-traitant-6-bonnes-pratiques-pour-respecter-les-donnees>
