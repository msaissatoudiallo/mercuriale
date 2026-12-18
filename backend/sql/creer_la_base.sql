-- ═════════════════════════════════════════════════════════════════════
-- Mercuriale MD5 · création de la base (ticket #22)
--
-- D'après le schéma de docs/BASE_DE_DONNEES.md (ticket #25), lui-même
-- adapté du script des CMO (supabase/nouvelle_base_mercuriale_complete.sql).
--
-- Mode d'emploi : Supabase > SQL Editor > New query, coller tout le fichier,
-- puis « Run ». On peut le relancer sans risque : rien n'est créé deux fois.
--
-- Sécurité : RLS activée sur toutes les tables, sans aucune règle.
-- Seule la clé secrète du serveur (service_role), utilisée par notre API
-- FastAPI, peut lire et écrire. La clé publique (anon) ne voit rien.
-- ═════════════════════════════════════════════════════════════════════


-- 1. Boulangeries : une ligne par boulangerie cliente
create table if not exists public.boulangeries (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  nom text not null,
  email text,
  demo boolean not null default false
);


-- 2. Fournisseurs d'une boulangerie, leurs autres noms et leurs coordonnées
create table if not exists public.fournisseurs (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  boulangerie_id uuid not null references public.boulangeries (id) on delete cascade,
  nom text not null,
  autres_noms text[] not null default '{}',
  slug text,
  email text,
  telephone text,
  contact text,
  unique (boulangerie_id, nom)
);


-- 3. Documents envoyés (facture ou devis) et leur statut
create table if not exists public.documents (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  boulangerie_id uuid not null references public.boulangeries (id) on delete cascade,
  type_document text not null check (type_document in ('facture', 'devis')),
  statut text not null default 'en_attente'
    check (statut in ('en_attente', 'validee', 'refusee', 'expiree')),
  fournisseur_id bigint references public.fournisseurs (id) on delete set null,
  fournisseur_lu text,
  numero_document text,
  date_document date,
  nom_fichier text,
  chemin_fichier text,
  lignes_lues jsonb,
  nb_lignes integer,
  nb_doutes integer,
  qualite_image text,
  informations text,
  corrections jsonb,
  traite_le timestamptz,
  modele_ia text,
  demo boolean not null default false
);
create index if not exists documents_doublon
  on public.documents (boulangerie_id, fournisseur_id, numero_document);


-- 4. Lignes des factures validées : les prix réellement payés
create table if not exists public.lignes_facture (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  boulangerie_id uuid not null references public.boulangeries (id) on delete cascade,
  document_id bigint references public.documents (id) on delete cascade,
  fournisseur_id bigint references public.fournisseurs (id) on delete set null,
  numero_document text,
  date_document date,
  libelle_exact text,
  produit text,
  quantite numeric,
  prix_unitaire_ht numeric,
  montant_ht numeric,
  poids_ou_volume_unitaire numeric,
  unite_contenance text,
  nb_unites_par_colis numeric,
  unite_base text check (unite_base in ('kg', 'L', 'unite')),
  quantite_base numeric,
  prix_par_unite_base numeric,
  confiance numeric,
  doute boolean not null default false,
  motif_doute text
);
create index if not exists lignes_facture_produit
  on public.lignes_facture (boulangerie_id, produit, date_document);


-- 5. Lignes des devis validés : les prix proposés par un fournisseur
create table if not exists public.lignes_devis (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  boulangerie_id uuid not null references public.boulangeries (id) on delete cascade,
  document_id bigint references public.documents (id) on delete cascade,
  fournisseur_id bigint references public.fournisseurs (id) on delete set null,
  numero_document text,
  date_document date,
  date_fin_validite date,
  type_prix text not null default 'habituel'
    check (type_prix in ('habituel', 'promo', 'au_cours')),
  libelle_exact text,
  produit text,
  unite_base text check (unite_base in ('kg', 'L', 'unite')),
  prix_par_unite_base numeric,
  confiance numeric,
  doute boolean not null default false,
  motif_doute text
);
create index if not exists lignes_devis_produit
  on public.lignes_devis (boulangerie_id, produit, date_document);


-- 6. Alertes : hausse de prix ou « moins cher ailleurs »
create table if not exists public.alertes (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  boulangerie_id uuid not null references public.boulangeries (id) on delete cascade,
  document_id bigint references public.documents (id) on delete set null,
  fournisseur_id bigint references public.fournisseurs (id) on delete set null,
  type_alerte text not null
    check (type_alerte in ('hausse', 'moins_cher_ailleurs', 'hausse_et_moins_cher_ailleurs')),
  numero_document text,
  date_document date,
  produit text,
  fournisseur text,
  unite_base text,
  ancien_prix numeric,
  date_ancien_prix date,
  nouveau_prix numeric,
  variation_pct numeric,
  quantite_30j numeric,
  impact_mensuel numeric,
  fournisseur_moins_cher text,
  prix_moins_cher numeric,
  date_prix_moins_cher date,
  ecart_pct numeric,
  economie_mensuelle numeric,
  alerte text,
  sources text,
  doutes text,
  message_negociation text,
  redaction_ia_conservee boolean
);
-- Mise à jour d'une base déjà créée : 3e type d'alerte (hausse ET moins cher ailleurs)
alter table public.alertes drop constraint if exists alertes_type_alerte_check;
alter table public.alertes add constraint alertes_type_alerte_check
  check (type_alerte in ('hausse', 'moins_cher_ailleurs', 'hausse_et_moins_cher_ailleurs'));
create index if not exists alertes_boulangerie
  on public.alertes (boulangerie_id, created_at);


-- 7. Décisions du boulanger : une seule par alerte, modifiable (« changer d'avis »)
create table if not exists public.decisions (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  alerte_id bigint not null references public.alertes (id) on delete cascade,
  produit text,
  fournisseur text,
  choix text not null check (choix in ('Négocier', 'Changer de fournisseur', 'Garder')),
  date date not null default current_date,
  modifie_le timestamptz,
  message_envoye_le timestamptz
);
create unique index if not exists decisions_une_par_alerte
  on public.decisions (alerte_id);
-- Ajout du 18/12 (#31) : date d'envoi du message de négociation, par le
-- boulanger. Sans effet si la colonne existe déjà (base créée après cet ajout).
alter table public.decisions add column if not exists message_envoye_le timestamptz;


-- 8. Cache du marché (INSEE, BCE), commun à toutes les boulangeries
create table if not exists public.marche_cache (
  id integer primary key,
  insee_xml text,
  bce_csv text,
  maj timestamptz
);
insert into public.marche_cache (id) values (1) on conflict (id) do nothing;


-- ─────────────────────────────────────────────────────────────────────
-- Sécurité
-- ─────────────────────────────────────────────────────────────────────

-- Le verrou (RLS) sur chaque table, sans aucune règle
alter table public.boulangeries   enable row level security;
alter table public.fournisseurs   enable row level security;
alter table public.documents      enable row level security;
alter table public.lignes_facture enable row level security;
alter table public.lignes_devis   enable row level security;
alter table public.alertes        enable row level security;
alter table public.decisions      enable row level security;
alter table public.marche_cache   enable row level security;

-- L'accès est donné uniquement au serveur (service_role), jamais au public
revoke all on all tables in schema public from anon, authenticated;
grant usage on schema public to service_role;
grant select, insert, update, delete on all tables in schema public to service_role;
grant usage, select on all sequences in schema public to service_role;

-- Espace de stockage privé pour les photos et PDF envoyés
-- (effacés par l'API après validation ou refus, au plus tard après 8 jours)
insert into storage.buckets (id, name, public)
values ('documents', 'documents', false)
on conflict (id) do nothing;


-- ─────────────────────────────────────────────────────────────────────
-- Données de démonstration
-- ─────────────────────────────────────────────────────────────────────

-- Une boulangerie de démonstration (fictive)
insert into public.boulangeries (nom, demo)
select 'Fournil Varenne (démonstration)', true
where not exists (select 1 from public.boulangeries where demo);
