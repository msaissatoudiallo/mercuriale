# Mercuriale

**L'agent lit. Le boulanger décide.**

Mercuriale surveille les prix des fournisseurs d'une boulangerie artisanale. Le boulanger prend sa facture en photo, l'agent la lit, ramène chaque prix au kilo ou au litre et le compare à ses anciennes factures, aux autres fournisseurs et au marché. Quand un prix monte, il prévient le boulanger, chiffre ce que ça lui coûte par mois et lui prépare un message de négociation. La décision reste au boulanger.

> Statut : en construction (semaine du 14 au 18 décembre 2026).
>
> **En ligne :** https://mercuriale.onrender.com (version de test, mise à jour à chaque fusion dans `dev`)

---

## Le problème

Dans une petite boulangerie, tout se fait à la main : les factures s'empilent, et pour savoir si un prix a monté il faut retrouver l'ancienne facture, refaire le calcul au kilo, puis comparer. Personne n'a le temps, donc les hausses passent sans qu'on les voie.

## Ce que fait Mercuriale

1. **Photo** : le boulanger scanne une facture ou un tarif fournisseur.
2. **Vérifier** : l'agent montre ce qu'il a lu, ligne par ligne ; le boulanger corrige ou valide.
3. **Décider** : pour chaque hausse, le boulanger choisit de négocier, de changer de fournisseur ou de garder.

À venir cette semaine :
- courbe de prix par produit, une courbe par fournisseur ;
- liste des grossistes français suivis ;
- backtest sur 2 à 3 ans de prix pour chiffrer l'économie possible ;
- fiabilité des fournisseurs (retards de livraison).

## Les 3 règles

1. **L'IA lit, le code calcule.** L'IA extrait le texte des factures ; tous les calculs sont faits par du code vérifiable.
2. **Le boulanger valide.** Rien n'est enregistré sans sa validation.
3. **Rien n'est envoyé aux fournisseurs.** Le message de négociation est un brouillon que le boulanger envoie lui-même.

## Architecture

Écrans Vue.js et serveur FastAPI hébergés chez Render (Francfort), base et stockage chez Supabase (Paris), une IA pour lire les documents et l'INSEE pour le marché. Le schéma, qui parle à quoi et ce que ça coûte : [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Origine du projet

Mercuriale a été imaginé et prototypé par l'équipe CMO de HETIC (**Kevin, Corto, Evan et Faly**) dans le cadre du hackathon « AI Agents for Founders ». Leur version, construite avec n8n, est ici : https://github.com/kevin91420/mercuriale

Ce dépôt est la reprise en Python par l'équipe MD5 Data & IA, qui accompagne les CMO comme prestataire (data, produit, conseil). Nous sommes partis d'un dépôt neuf plutôt que d'un fork, pour avoir un code Python propre et séparé de la version n8n, que les CMO gardent pour leur propre rendu.

## Équipe

| Équipe | Rôle | Membres |
|---|---|---|
| CMO | Chefs de projet : vision, besoins, décisions | Kevin, Corto, Evan, Faly |
| MD5, binôme data | Données, backtest, analyse des prix | Audrey, Jane |
| MD5, binôme produit | Application, expérience utilisateur | Melvyn, Aïssatou |

## Stack technique

| Partie | Outil |
|---|---|
| Backend (API) | Python, FastAPI |
| Frontend (écrans) | Vue.js |
| Base de données | Supabase |
| Lecture des factures | IA gratuite (choix final : #23), clé gardée sur le serveur |
| Données marché | INSEE |
| Hébergement | Render, région Francfort (voir `docs/DEPLOIEMENT.md`) |

## Organisation du dépôt

```
backend/     API FastAPI : lecture, calculs, alertes
frontend/    Application Vue.js
data/        Données et scripts du backtest
docs/        Manifesto, architecture, comptes rendus
reference/   Démo d'origine des CMO et documents de test fictifs
```

## Installation

À compléter dès que le backend et le frontend sont en place.

## Sécurité et données

- **Aucune clé dans le code.** Les clés vont dans un fichier `.env` local, jamais envoyé sur GitHub. Le modèle est dans `.env.example`.
- **La clé de l'IA reste sur le serveur** (variables d'environnement de Render), jamais dans le navigateur ni dans le code.
- **Documents fictifs uniquement** pour les tests : aucune vraie facture, aucune donnée personnelle.
- Les documents envoyés ne sont gardés que le temps nécessaire.

## Avancement

- [x] Dépôt, règles de sécurité, README
- [ ] Reprise de la démo CMO dans `reference/` (après accord des CMO)
- [ ] Backend FastAPI
- [ ] Frontend Vue.js
- [ ] Backtest et données fournisseurs
- [x] Déploiement en ligne (version de test) : https://mercuriale.onrender.com
- [ ] Vidéo de présentation
