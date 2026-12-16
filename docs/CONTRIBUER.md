# Comment on travaille

## Les branches

```
main      ← version stable, celle qu'on montre (jamais de travail direct ici)
 └─ dev   ← on assemble le travail des deux binômes
     ├─ product  ← binôme produit (Melvyn, Aïssatou) : backend, frontend, UX
     │    └─ feat/<ticket>  ← une branche par ticket
     └─ data     ← binôme data (Audrey, Jane) : données, backtest, analyses
          └─ feat/<ticket>  ← une branche par ticket
```

- On ne code **jamais** sur `main` ni sur `dev`.
- `product` et `data` partent de `dev` et reviennent dans `dev` par une **Pull Request**.
- Pour chaque ticket, on crée une branche `feat/<nom-court>` à partir de `product` ou `data`, et on la renvoie dans sa branche de binôme par une Pull Request.
- `dev` part vers `main` par une Pull Request, **uniquement quand tout marche** (en général à la fin d'un milestone).
- Chaque Pull Request, **même vers `product` ou `data`**, est relue par au moins une autre personne avant d'être fusionnée. Pour valider, on utilise le bouton **Review changes → Approve** (un simple commentaire ne compte pas comme une approbation).
- **Force push interdit** sur `main`, `dev`, `product` et `data`, sauf accord de toute l'équipe.

## Qui modifie quels dossiers

Git ne crée un conflit que si deux personnes modifient le même fichier. Chacun travaille donc dans ses dossiers :

| Dossier ou fichier | Qui |
|---|---|
| `backend/`, `frontend/`, `.env.example`, `.gitignore` | Melvyn |
| `docs/`, `reference/`, `README.md` à la racine | Aïssatou |
| `data/` | Audrey, Jane |

Pour toucher au dossier d'un autre, on le prévient d'abord.

## Un ticket par tâche

Toute tâche, même petite, a son **ticket** (une issue GitHub). Un ticket contient :

- **Contexte** : pourquoi on le fait ;
- **À faire** : ce qui est attendu, concrètement ;
- **Critères d'acceptation** : comment on sait que c'est fini ;
- un **label** (binôme et type), un **milestone** (l'échéance), une **personne assignée**.

Chaque ticket est rattaché à un **ticket parent** : `Data`, `Product` ou `Commun` (organisation, décisions, livrables partagés).

Le ticket avance dans le tableau du Project : `À faire` → `En cours` → `En relecture` → `Terminé`.

## Des commits atomiques

Un commit = **une seule chose**, liée à **un seul ticket**. Format :

```
type(portée): ce qui change (#numéro du ticket)
```

| Type | Quand |
|---|---|
| `feat` | nouvelle fonctionnalité |
| `fix` | correction de bug |
| `data` | données, scripts d'analyse, backtest |
| `docs` | documentation |
| `test` | tests |
| `chore` | configuration, outillage, rangement |
| `refactor` | on réorganise le code sans ajouter de fonctionnalité |

Exemples :
- `feat(backend): route /health qui répond OK (#6)`
- `data(sources): tableau des sources de prix fournisseurs (#5)`
- `docs(workflow): règles de branches et de commits (#10)`

On ne commite jamais sur un ticket parent (`Data`, `Product`, `Commun`) : toujours sur le ticket de la tâche.

**Ajouter les fichiers un par un :** `git add <fichier précis>`. Jamais `git add .` ni `git add *` (on risque d'envoyer un `.env` ou un fichier qui n'a rien à voir).

## Fermer les tickets

GitHub ne ferme un ticket tout seul que si la Pull Request arrive dans la branche par défaut (`dev`).

- Pull Request `feat/...` → `product` ou `data` : écrire `Ticket #7` dans la description, puis **fermer le ticket à la main** après la fusion.
- Pull Request `product` ou `data` → `dev` : écrire `Closes #n` pour les tickets encore ouverts.

## Le cycle d'une tâche

```
git checkout product                  # ou data
git pull origin product               # récupérer le dernier travail du binôme
git checkout -b feat/ecran-scanner    # une branche pour ce ticket
# ... travailler ...
git status                            # vérifier la liste : aucun .env, aucun fichier en trop
git add <fichiers précis>
git commit -m "feat(frontend): écran Scanner (#7)"
git push origin feat/ecran-scanner
```

Puis sur GitHub :
1. Pull Request `feat/ecran-scanner` → `product`, avec `Ticket #7` dans la description.
2. Relecture par une autre personne (Approve), puis fusion.
3. Fermer le ticket #7 à la main (la fusion dans `product` ne le ferme pas).

À retenir :
- `git pull origin product` (ou `data`) **avant de commencer et avant chaque push** sur une branche partagée.
- Après une fusion faite en local (`git merge`), **toujours `git push`** : sinon GitHub et l'hébergeur ne voient rien.

## Sécurité

- **Aucune clé, aucun mot de passe dans le code.** Uniquement dans `.env` (ignoré par git). Modèle : `.env.example`.
- Avant chaque commit : `git status` pour vérifier qu'aucun `.env` n'est dans la liste.
- Uniquement des documents de test **fictifs**.
