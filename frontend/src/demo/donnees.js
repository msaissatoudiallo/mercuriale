/*
  Données de démonstration : une boulangerie fictive, « Fournil Varenne » (ticket #21).

  Source : démo des CMO, mini-app/index.html du dépôt https://github.com/kevin91420/mercuriale
  (commit dde81a1, identique à la version en ligne le 16/12/2026), lignes 2920 à 2976 (DEMO_FALLBACK).
  Tous les noms, prix et documents sont fictifs. L'application l'affiche avec le
  bandeau « Mode démo · données fictives ».
  Choix : partir exactement des données de la démo, avec la même forme que la
  réponse de leur serveur (alertes à décider, prix, documents à valider...).
  Nos écrans fonctionnent ainsi avant que notre API FastAPI soit prête, et
  l'API n'aura qu'à renvoyer la même forme.
  Une correction (#49) : semaine.a_gagner vaut 265 (beurre 242 + crème 23) au lieu
  de 474, pour être égal à la somme des alertes à décider, comme dans leur calcul n8n.
*/

export const DONNEES_DEMO = {
  genere_le: '2026-12-14T13:35:25.348Z',
  semaine: { hausse_mensuelle: 283, a_gagner: 265, produits: ['Beurre de tourage 82 %', 'Sucre semoule', 'Crème 35 %'] },
  a_decider: [
    {
      id: 105, type_alerte: 'hausse_et_ailleurs', produit: 'Beurre de tourage 82 %', fournisseur: 'Grossiste Leduc',
      unite: 'kg', ancien_prix: 8.2, date_ancien_prix: '2026-11-09', nouveau_prix: 9.3, variation_pct: 13.4,
      impact_mensuel: 242, quantite_30j: 220, fournisseur_moins_cher: 'Crèmerie du Bocage', prix_moins_cher: 8.35,
      ecart_pct: 11.4, economie_mensuelle: 209, a_gagner: 242,
      doutes: 'S\'agit-il de la même qualité de beurre (AOP, origine, technicité pour le tourage) ? Le conditionnement en plaques de 2kg est-il identique chez les deux fournisseurs ?',
      message_negociation: 'Bonjour, j\'ai constaté sur ma dernière facture du 14/11/2026 que le prix du beurre de tourage est passé de 8,20 €/kg à 9,30 €/kg. Par ailleurs, je reçois actuellement des propositions autour de 8,35 €/kg pour ce produit. Pourriez-vous faire un geste commercial sur ce tarif afin de maintenir notre collaboration ? Cordialement, Fournil Varenne.',
      sources: 'Facture Grossiste Leduc n°F-2026-1240 du 14/11/2026. Ancien prix de 8,20 €/kg constaté le 09/11/2026.',
      marche_france: { indice: 'Beurre', de: 'du beurre', mois: 'octobre 2026', evolution_1_mois: -0.8, evolution_3_mois: 0.2, evolution_1_an: -5.6, tendance: 'stable', source: 'INSEE, prix de production de l\'industrie française pour le marché français', approximatif: false, amont: { indice: 'Lait de vache', evolution_3_mois: 1.6, evolution_1_an: -9.2 } },
      marche_au_rythme: { mois_compares: 1, evolution_marche: -0.8, prix_kg: 8.13, ecart_kg: 1.17, ecart_points: 14.2 }
    },
    {
      id: 101, type_alerte: 'ailleurs', produit: 'Crème 35 %', fournisseur: 'Grossiste Leduc', unite: 'L',
      ancien_prix: 4.95, date_ancien_prix: '2026-10-24', nouveau_prix: 4.95, variation_pct: 0, impact_mensuel: 0,
      quantite_30j: 48, fournisseur_moins_cher: 'Crèmerie du Bocage', prix_moins_cher: 4.48, ecart_pct: 10.5,
      economie_mensuelle: 23, a_gagner: 23,
      doutes: 'La crème concurrente possède-t-elle le même taux de foisonnement ? S\'agit-il d\'un conditionnement identique en brique de 1L ?',
      message_negociation: 'Bonjour, je fais actuellement le point sur mes achats concernant la CREME UHT 35% 1L facturée 4,95 €/L. J\'ai reçu des propositions autour de 4,48 €/L. Pourriez-vous me proposer une meilleure offre ? Cordialement, Fournil Varenne.',
      sources: 'Facture Grossiste Leduc n° F-2026-1201 du 05/11/2026.',
      marche_france: { indice: 'Crème', de: 'de la crème', mois: 'octobre 2026', evolution_1_mois: -2.1, evolution_3_mois: -2.5, evolution_1_an: -5.9, tendance: 'baisse', source: 'INSEE', approximatif: false },
      marche_au_rythme: { mois_compares: 1, evolution_marche: -2.1, prix_kg: 4.85, ecart_kg: 0.1, ecart_points: 2.1 }
    }
  ],
  prix: [
    { produit: 'Beurre de tourage 82 %', fournisseur: 'Grossiste Leduc', unite: 'kg', prix: 9.3, date: '2026-11-14', variation_pct: 13.4, moins_cher: { prix: 8.35, fournisseur: 'Crèmerie du Bocage' }, marche_france: { evolution_3_mois: 0.2, approximatif: false } },
    { produit: 'Crème 35 %', fournisseur: 'Grossiste Leduc', unite: 'L', prix: 5.25, date: '2026-11-09', variation_pct: 6.1, moins_cher: null, marche_france: { evolution_3_mois: -2.5, approximatif: false } },
    { produit: 'Farine T65', fournisseur: 'Moulin de la Vallée', unite: 'kg', prix: 0.8, date: '2026-11-17', variation_pct: 0, moins_cher: null, marche_france: { evolution_3_mois: 1.7, approximatif: false } }
  ],
  decisions: [],
  // Historique, onglets Factures et Devis (#67) : une facture validée, fictive
  historique: {
    factures: [
      {
        id: 21, type_document: 'facture', fournisseur: 'Grossiste Leduc', numero_document: 'F-2026-1215', date_document: '2026-11-09', valide_le: '2026-11-09', total_ht: 557.25,
        lignes: [
          { produit: 'Beurre de tourage 82 %', libelle_exact: 'PLAQ BEUR TOUR 82% 2KG', quantite: 30, prix_unitaire_ht: 16.4, montant_ht: 492, unite_base: 'kg', prix_par_unite_base: 8.2, doute: false, motif_doute: null },
          { produit: 'Crème 35 %', libelle_exact: 'CREME UHT 35% 1L', quantite: 12, prix_unitaire_ht: 5.25, montant_ht: 63, unite_base: 'L', prix_par_unite_base: 5.25, doute: false, motif_doute: null },
          { produit: 'Levure fraîche', libelle_exact: 'LEVURE FRAICHE 500G', quantite: 1, prix_unitaire_ht: 2.25, montant_ht: 2.25, unite_base: 'kg', prix_par_unite_base: 4.5, doute: false, motif_doute: null }
        ]
      }
    ],
    devis: []
  },
  a_valider: [
    {
      id: 31, source: 'app', qualite_image: 'nette', avertissement: null,
      informations: 'Frais de livraison de 12,00 € HT sur la facture : ils ne sont pas comptés dans vos prix au kilo.',
      attendre: null, fournisseur: 'Grossiste Leduc', type_document: 'facture', numero_document: 'F-2026-1310',
      date_document: '2026-12-12', nb_lignes: 2, nb_doutes: 1,
      lignes: [
        { produit: 'Beurre de tourage 82 %', libelle_exact: 'PLAQ BEUR TOUR 82% 2KG', quantite: 10, prix_unitaire_ht: 18.6, montant_ht: 186, prix_par_unite_base: 9.3, unite_base: 'kg', doute: false, motif_doute: null },
        { produit: 'Oeufs entiers liquides', libelle_exact: 'OEUF ENT LIQ', quantite: 3, prix_unitaire_ht: 9.4, montant_ht: 28.2, prix_par_unite_base: null, unite_base: 'L', doute: true, motif_doute: 'contenance introuvable sur la ligne' }
      ]
    }
  ],
  infos: [{ id: 41, genre: 'doublon', message: 'La facture n° F-2026-1240 de Grossiste Leduc était déjà enregistrée (reçue le 14/11).' }],
  resume_semaine: { id: 51, message: 'Cette semaine, 3 hausses chez Grossiste Leduc : 283 € de plus par mois. Le beurre pèse le plus lourd.' },
  marche: {
    lignes: [
      { cle: 'fruits', libelle: 'Fruits frais', mois: 'octobre 2026', evolution_3_mois: 13.9, evolution_1_an: 15.7, tendance: 'hausse' },
      { cle: 'oeufs', libelle: 'Œufs', mois: 'octobre 2026', evolution_3_mois: 8.2, evolution_1_an: -5.8, tendance: 'hausse' },
      { cle: 'citrons', libelle: 'Citrons', mois: 'novembre 2026', evolution_3_mois: -7, evolution_1_an: -4.9, tendance: 'baisse', prix_kg: 3.87, prix_libelle: 'prix moyen en magasin' }
    ],
    sources: 'INSEE (indices et prix moyens, mise à jour mensuelle), BCE pour le taux euro-dollar'
  }
};

