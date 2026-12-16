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

Dans la Pull Request, écrire `Closes #4`.

**Attention :** GitHub ne ferme un ticket tout seul que si la Pull Request arrive dans la branche par défaut (`dev`). Pour une Pull Request `feat/...` → `product` ou `data`, **on ferme le ticket à la main** après la fusion.

## Le cycle d'une tâche

```
git checkout product                  # ou data
git pull origin product               # récupérer le dernier travail du binôme
git checkout -b feat/ecran-scanner    # une branche pour ce ticket
# ... travailler ...
git add <fichiers précis>
git commit -m "feat(frontend): écran Scanner (#7)"
git push origin feat/ecran-scanner
```

Puis sur GitHub :
1. Pull Request `feat/ecran-scanner` → `product`, avec `Closes #7` dans la description.
2. Relecture par une autre personne, puis fusion.
3. Fermer le ticket #7 à la main (la fusion dans `product` ne le ferme pas).

## Sécurité

- **Aucune clé, aucun mot de passe dans le code.** Uniquement dans `.env` (ignoré par git). Modèle : `.env.example`.
- Avant chaque commit : `git status` pour vérifier qu'aucun `.env` n'est dans la liste.
- Uniquement des documents de test **fictifs**.
