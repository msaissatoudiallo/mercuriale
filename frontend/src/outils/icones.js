/*
  Tracés des icônes au trait (ticket #21).

  Source : démo des CMO, mini-app/index.html du dépôt https://github.com/kevin91420/mercuriale
  (commit dde81a1, identique à la version en ligne le 16/12/2026), lignes 2645 à 2697 et 2849 à 2867.
  Chaque icône est une chaîne de tracés SVG séparés par « M » : le composant
  Icone.vue la découpe en plusieurs <path>, comme la fonction icone() de la démo.
  Choix : garder les données à part des composants, pour que tous les écrans
  partagent les mêmes dessins.
*/

export const ICONES = {
  beurre: 'M3 11.5h13v6H3z M3 11.5l4.5-4.5h13L16 11.5 M20.5 7v6L16 17.5 M7.5 11.5v6',
  farine: 'M12 21V8.5 M12 8.5c-2.2 0-3.5-1.3-3.5-3.5 2.2 0 3.5 1.3 3.5 3.5z M12 8.5c2.2 0 3.5-1.3 3.5-3.5-2.2 0-3.5 1.3-3.5 3.5z M12 13.5c-2.2 0-3.5-1.3-3.5-3.5 2.2 0 3.5 1.3 3.5 3.5z M12 13.5c2.2 0 3.5-1.3 3.5-3.5-2.2 0-3.5 1.3-3.5 3.5z M12 18.5c-2.2 0-3.5-1.3-3.5-3.5 2.2 0 3.5 1.3 3.5 3.5z M12 18.5c2.2 0 3.5-1.3 3.5-3.5-2.2 0-3.5 1.3-3.5 3.5z',
  sucre: 'M12 3l8 4.5v9L12 21l-8-4.5v-9z M4 7.5l8 4.5 8-4.5 M12 12v9',
  creme: 'M9.5 3h5v3l2.5 3.5V19a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V9.5L9.5 6z M7 13h10',
  oeufs: 'M13.8 3.2c3.3.9 5.2 6.8 4 11.3a6.8 6.8 0 0 1-13.1-3.5c1.2-4.5 5.8-8.7 9.1-7.8z M8 12.5a3.3 3.3 0 0 0 2.3 4',
  chocolat: 'M7.5 3h9A2.5 2.5 0 0 1 19 5.5v13a2.5 2.5 0 0 1-2.5 2.5h-9A2.5 2.5 0 0 1 5 18.5v-13A2.5 2.5 0 0 1 7.5 3z M5 9h14 M5 15h14 M12 3v18',
  lait: 'M8 3h8 M9 3v3l-2 3v10a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2V9l-2-3V3 M7 12h10',
  defaut: 'M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z M3 7.5l9 4.5 9-4.5 M12 12v9',
  croissant: 'M3.5 16c0-5.5 3.8-9.5 8.5-9.5s8.5 4 8.5 9.5c0 1.2-1.3 1.8-2.3 1.1-1.7-1.3-3.6-2.1-6.2-2.1s-4.5.8-6.2 2.1c-1 .7-2.3.1-2.3-1.1z M9.3 7l1.1 8.1 M14.7 7l-1.1 8.1',
  fromage: 'M3 11l12-6c3.3 0 6 2.7 6 6v7.5H3z M3 11h18 M8 14.6h.01 M13.5 15.4h.01 M17.2 14h.01',
  pot: 'M8 3h8v3H8z M7 6h10a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z M9 11h6v5H9z',
  bol: 'M3 11h18a9 9 0 0 1-18 0z M13.5 11l5.5-7',
  noisette: 'M5 11a7 7 0 0 1 14 0z M6.2 11c.2 5 2.5 8.8 5.8 10 3.3-1.2 5.6-5 5.8-10 M12 4V2.5',
  pomme: 'M12 7.5c-1.6-1.4-4-1.8-5.8-.5C3.8 8.8 3.5 12.3 4.8 15.5 6 18.4 8.2 20.5 10 20.5c.8 0 1.3-.4 2-.4s1.2.4 2 .4c1.8 0 4-2.1 5.2-5 1.3-3.2 1-6.7-1.4-8.5-1.8-1.3-4.2-.9-5.8.5z M12 7.5c0-2 .9-3.6 2.8-4.3',
  poire: 'M12 6.5c-1.7 0-3 1.3-3 3 0 1.2-.6 2-1.5 3.2C6.5 14 6 15.2 6 16.5 6 19 8.7 21 12 21s6-2 6-4.5c0-1.3-.5-2.5-1.5-3.8-.9-1.2-1.5-2-1.5-3.2 0-1.7-1.3-3-3-3z M12 6.5V3.2 M12 3.8c1.1-.3 2.2.1 2.9 1',
  citron: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 7.5v9 M8.1 9.75l7.8 4.5 M15.9 9.75l-7.8 4.5',
  cerises: 'M4.5 16.5a3.5 3.5 0 1 0 7 0 3.5 3.5 0 1 0-7 0z M13.5 14.5a3.5 3.5 0 1 0 7 0 3.5 3.5 0 1 0-7 0z M8.3 13c.6-4 2.7-7.3 6.7-9.5 M16.8 11c-.2-3-.8-5.5-1.8-7.5 M15 3.5c1.7.1 3.2.8 4.3 2',
  goutte: 'M12 3c-4 5-6 8-6 11a6 6 0 0 0 12 0c0-3-2-6-6-11z M9.3 14.2a2.7 2.7 0 0 0 2.7 2.7',
  bulles: 'M5.5 15a4 4 0 1 0 8 0 4 4 0 1 0-8 0z M14 9.2a2.6 2.6 0 1 0 5.2 0 2.6 2.6 0 1 0-5.2 0z M7.7 5.5a1.6 1.6 0 1 0 3.2 0 1.6 1.6 0 1 0-3.2 0z',
  saliere: 'M8 9h8l1 10.5a1.5 1.5 0 0 1-1.5 1.5h-7A1.5 1.5 0 0 1 7 19.5z M8 9a4 4 0 0 1 8 0 M10.6 6.9h.01 M13.4 6.9h.01',
  sac: 'M8 3h8l-1.5 3.5c3 2 4.5 5.5 4.5 8.5 0 3.5-2.5 6-7 6s-7-2.5-7-6c0-3 1.5-6.5 4.5-8.5z M9.5 6.5h5',
  carton: 'M3.5 8.5h17v11a1.5 1.5 0 0 1-1.5 1.5H5a1.5 1.5 0 0 1-1.5-1.5z M3.5 8.5 6 4h12l2.5 4.5 M12 4v4.5 M9.5 13h5'
};
// Une icône par produit ou par famille INSEE (Mes prix, Marché France, À décider) : la première règle qui correspond gagne
export const REGLES_ICONES = [
  [/viennoiserie|patisserie|croissant|brioche/, 'croissant'],
  [/chocolat|cacao/, 'chocolat'],
  [/beurre/, 'beurre'],
  [/creme/, 'creme'],
  [/fromage/, 'fromage'],
  [/lait/, 'lait'],
  [/oeuf/, 'oeufs'],
  [/farine|\bble\b/, 'farine'],
  [/sucre|cassonade/, 'sucre'],
  [/huile|matieres? grasses?|margarine/, 'goutte'],
  [/confiture|nappage|miel/, 'pot'],
  [/puree|compote/, 'bol'],
  [/fruits? secs?|amande|noisette|noix|pistache/, 'noisette'],
  [/pomme/, 'pomme'],
  [/poire/, 'poire'],
  [/citron|orange|agrume/, 'citron'],
  [/fruit/, 'cerises'],
  [/\bsel\b|arome|epice|vanille|graine/, 'saliere'],
  [/levure/, 'bulles'],
  [/amidon|fecule/, 'sac'],
  [/emballage|carton|papier|sachet/, 'carton']
];
/**
 * Renvoie le tracé de l'icône au trait d'un produit ou d'une famille du marché.
 * Le nom est mis en minuscules et sans accents, puis la première règle de
 * REGLES_ICONES qui correspond gagne ; sinon, une caisse (icône par défaut).
 */
export function iconeProduit(nom) {
  var n = String(nom || '').toLowerCase().replace(/œ/g, 'oe').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  for (var i = 0; i < REGLES_ICONES.length; i++) if (REGLES_ICONES[i][0].test(n)) return ICONES[REGLES_ICONES[i][1]];
  return ICONES.defaut;
}

export const FLECHE_HAUT = 'M7 17 17 7 M9 7h8v8';
export const FLECHE_BAS = 'm7 7 10 10 M17 9v8H9';
export const CHEVRON = 'm9 6 6 6-6 6';
export const CHEVRON_BAS = 'm6 9 6 6 6-6';
export const RETOUR = 'm15 6-6 6 6 6';
export const ICONE_NEGO = 'M20 11.5a7.5 7.5 0 0 1-11.2 6.5L4.5 19.5l1.4-4A7.5 7.5 0 1 1 20 11.5z';
export const ICONE_CHANGER = 'M4 8h13 M13.5 4.5 17 8l-3.5 3.5 M20 16H7 M10.5 12.5 7 16l3.5 3.5';
export const ICONE_GARDER = 'M12 20s-7-4.4-7-9.6A4 4 0 0 1 12 8a4 4 0 0 1 7 2.4C19 15.6 12 20 12 20z';
export const ICONE_ACTUALISER = 'M20 11a8 8 0 1 0-2.3 5.7 M20 4v7h-7';
export const ICONE_PHOTO = 'M4 9a2 2 0 0 1 2-2h1.6l1.2-1.8h6.4L16.4 7H18a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z M15.2 13a3.2 3.2 0 1 1-6.4 0 3.2 3.2 0 0 1 6.4 0z';
export const ICONE_IMPORT = 'M12 15V4 M7.5 8.5 12 4l4.5 4.5 M5 14v4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-4';
export const ICONE_OK = 'm5 12.5 4.5 4.5L19 7.5';
export const ICONE_BOUCLIER = 'M12 3l7 3v5c0 4.8-3 8.5-7 10-4-1.5-7-5.2-7-10V6l7-3z M12 8.5v4 M12 15.5h.01';
export const ICONE_DOC = 'M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z M14 3v5h5 M9 13h6 M9 17h4';
export const ICONE_INFO = 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M12 11v5 M12 8h.01';
export const ICONE_FERMER = 'M6 6l12 12 M18 6 6 18';
export const ICONE_COPIER = 'M9 9h10v10H9z M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1';
export const ICONE_CHERCHER = 'M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z M21 21l-4.35-4.35';
export const ICONE_EDITER = 'M16.5 3.5a2.1 2.1 0 0 1 3 3L8 18l-4 1 1-4z';
