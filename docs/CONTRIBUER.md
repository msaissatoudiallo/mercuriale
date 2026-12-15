# Comment on travaille

## Les branches

```
main      ← version stable, celle qu'on montre (jamais de travail direct ici)
 └─ dev   ← on assemble le travail des deux binômes
     ├─ product  ← binôme produit (Melvyn, Aïssatou) : backend, frontend, UX
     └─ data     ← binôme data (Audrey, Jane) : données, backtest, analyses
```

- On ne code **jamais** sur `main` ni sur `dev`.
- `product` et `data` partent de `dev` et reviennent dans `dev` par une **Pull Request**.
- `dev` part vers `main` par une Pull Request, **uniquement quand tout marche** (en général à la fin d'un milestone).
- Chaque Pull Request est relue par au moins une autre personne avant d'être fusionnée.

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

Exemples :
- `feat(backend): route /health qui répond OK (#4)`
- `data(backtest): import des prix Metro 2023-2025 (#9)`
- `docs(readme): section installation (#2)`

Dans la Pull Request, écrire `Closes #4` : le ticket se ferme tout seul à la fusion.

## Le cycle d'une tâche

```
git checkout product          # ou data
git pull origin dev           # récupérer le dernier travail commun
# ... travailler ...
git add <fichiers précis>
git commit -m "feat(frontend): écran Scanner (#7)"
git push origin product
```

Puis sur GitHub : Pull Request `product` → `dev`, avec `Closes #7`.

## Sécurité

- **Aucune clé, aucun mot de passe dans le code.** Uniquement dans `.env` (ignoré par git). Modèle : `.env.example`.
- Avant chaque commit : `git status` pour vérifier qu'aucun `.env` n'est dans la liste.
- Uniquement des documents de test **fictifs**.
