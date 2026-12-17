/*
  Logos produit en couleur : un dessin par produit courant en boulangerie (ticket #21).

  Source : démo des CMO, mini-app/index.html du dépôt https://github.com/kevin91420/mercuriale
  (commit dde81a1, identique à la version en ligne le 16/12/2026), lignes 2699 à 2847.
  Les données (LOGOS, REGLES_LOGOS, TEINTES_FARINE, EPI_DU_SAC) sont recopiées
  telles quelles. La fonction logoProduit() de la démo construisait le SVG
  elle-même ; ici, choisirLogo() renvoie seulement ce qu'il faut dessiner, et
  c'est le composant LogoProduit.vue qui dessine. Choix : séparer la règle (quel
  logo pour quel nom) du dessin, comme le veut Vue.
*/

import { ICONES } from './icones.js'

// ---------- Logos produit : un dessin par produit courant en boulangerie (trait encre + aplat de couleur) ----------
// Chaque logo : [forme pleine, couleur, traits en plus, détail plein, couleur du détail]
export const OEUF = 'M12 3c3.6 0 6.5 5.6 6.5 10.3a6.5 6.5 0 0 1-13 0C5.5 8.6 8.4 3 12 3z';
export const TABLETTE = 'M7.5 3h9A2.5 2.5 0 0 1 19 5.5v13a2.5 2.5 0 0 1-2.5 2.5h-9A2.5 2.5 0 0 1 5 18.5v-13A2.5 2.5 0 0 1 7.5 3z';
export const CARREAUX = 'M5 9h14 M5 15h14 M12 3v18';
export const BOITE = 'M6 7.5h12V19a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2z';
export const SAC = 'M8 3.5h8l-1.2 3c2.6 1.7 4.2 4.8 4.2 8.3 0 3.9-2.4 6.2-7 6.2s-7-2.3-7-6.2c0-3.5 1.6-6.6 4.2-8.3z';
export const SAC_FARINE = 'M7.2 6.5h9.6a2.7 2.7 0 0 1 2.7 2.7v8.6a3.2 3.2 0 0 1-3.2 3.2H7.7a3.2 3.2 0 0 1-3.2-3.2V9.2a2.7 2.7 0 0 1 2.7-2.7z';
export const TROIS_SUCRES = 'M4 13h7.5v7.5H4z M12.5 13H20v7.5h-7.5z M8.2 4.5h7.6V12H8.2z';
export const LOGOS = {
  croissant: ['M3.5 16c0-5.5 3.8-9.5 8.5-9.5s8.5 4 8.5 9.5c0 1.2-1.3 1.8-2.3 1.1-1.7-1.3-3.6-2.1-6.2-2.1s-4.5.8-6.2 2.1c-1 .7-2.3.1-2.3-1.1z', '#F6C274', 'M9.3 7l1.1 8.1 M14.7 7l-1.1 8.1'],
  chocoNoir: [TABLETTE, '#A87352', CARREAUX],
  chocoLait: [TABLETTE, '#DDB088', CARREAUX],
  chocoBlanc: [TABLETTE, '#FFF3D6', CARREAUX],
  pepites: ['M12 3.5c.6 2.2 4 3.6 4 6.2a4 4 0 0 1-8 0c0-2.6 3.4-4 4-6.2z M6.5 13.5c.4 1.5 2.6 2.4 2.6 4.2a2.6 2.6 0 0 1-5.2 0c0-1.8 2.2-2.7 2.6-4.2z M17.5 13.5c.4 1.5 2.6 2.4 2.6 4.2a2.6 2.6 0 0 1-5.2 0c0-1.8 2.2-2.7 2.6-4.2z', '#A87352'],
  cacao: [BOITE, '#B98562', 'M9.5 13.5h5', 'M5 4.5h14v3H5z', '#E9C7A8'],
  boiteLait: [BOITE, '#D5E6F7', 'M9.5 13.5h5', 'M5 4.5h14v3H5z', '#FFFFFF'],
  beurre: ['M3 11.5l4.5-4.5h13v6L16 17.5H3z', '#FFD867', 'M3 11.5h13 M16 11.5v6 M16 11.5l4.5-4.5 M7.5 11.5v6'],
  plaque: ['M2.5 13.5l5-5h14V11l-5 5h-14z', '#FFE596', 'M2.5 13.5h14 M16.5 13.5l5-5 M16.5 13.5V16'],
  margarine: ['M4.5 9.5h15l-1.4 9.2a2 2 0 0 1-2 1.8H7.9a2 2 0 0 1-2-1.8z', '#FFEDB0', '', 'M3.5 6.5h17v3h-17z', '#FFD867'],
  creme: ['M9.5 3h5v3l2.5 3.5V19a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V9.5L9.5 6z', '#FFF1CF', 'M7 13h10 M9.5 6h5'],
  lait: ['M6.5 4h11l-1.3 15.2a2 2 0 0 1-2 1.8H9.8a2 2 0 0 1-2-1.8z', '#FFFFFF', '', 'M7.1 10.5h9.8l-.75 8.7a2 2 0 0 1-2 1.8H9.85a2 2 0 0 1-2-1.8z', '#D3E6F8'],
  fromage: ['M3 11l12-6c3.3 0 6 2.7 6 6v7.5H3z', '#FFD98A', 'M3 11h18 M8 14.6h.01 M13.5 15.4h.01 M17.2 14h.01'],
  oeuf: [OEUF, '#FFE2BD', 'M8.7 13a3.4 3.4 0 0 0 2 3.6'],
  jaune: [OEUF, '#FFFFFF', '', 'M12 10.2a3.7 3.7 0 1 0 0 7.4 3.7 3.7 0 0 0 0-7.4z', '#FFC93C'],
  blancOeuf: [OEUF, '#FFFFFF', 'M8.7 13a3.4 3.4 0 0 0 2 3.6'],
  oeufLiquide: ['M6.5 7h11v12a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2z', '#FFF6E0', 'M6.5 7 9 3.5h6L17.5 7', 'M12 10.3c1.5 0 2.8 2.3 2.8 4.2a2.8 2.8 0 0 1-5.6 0c0-1.9 1.3-4.2 2.8-4.2z', '#FFC93C'],
  sacFarine: [SAC_FARINE, '#F7E9CC', 'M8.2 6.5 7 3h10l-1.2 3.5'],
  sac: [SAC, '#EFE5D2', 'M9.3 6.5h5.4 M9.5 14.5h5'],
  sucre: ['M6 7h12v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1z', '#FFFFFF', 'M6 7l1.8-3.5h8.4L18 7', 'M12 10.5l3 3.5-3 3.5-3-3.5z', '#BFDCF5'],
  sucreGlace: ['M4.5 7.5h15a7.5 6.5 0 0 1-15 0z', '#FFFFFF', 'M2.5 7.5h19 M8.5 17.5h.01 M12 19h.01 M15.5 17.5h.01 M10.2 20.8h.01 M13.8 20.8h.01'],
  cassonade: [TROIS_SUCRES, '#DDA66A'],
  morceaux: [TROIS_SUCRES, '#FFFFFF'],
  levure: ['M5.5 15a4 4 0 1 0 8 0 4 4 0 1 0-8 0z M14 9.2a2.6 2.6 0 1 0 5.2 0 2.6 2.6 0 1 0-5.2 0z M7.7 5.5a1.6 1.6 0 1 0 3.2 0 1.6 1.6 0 1 0-3.2 0z', '#EFDFC4'],
  levureSeche: ['M6.5 3.5h11v17h-11z', '#F4E8D0', 'M6.5 6.5h11 M6.5 17.5h11', 'M12 9.6a2.4 2.4 0 1 0 0 4.8 2.4 2.4 0 0 0 0-4.8z', '#E5C99A'],
  levain: ['M7 7.5h10V19a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2z', '#F1E3C8', 'M7 12h10 M10 15.5h.01 M13.6 17.3h.01 M13.2 14.4h.01', 'M6 4.5h12v3H6z', '#D9B88A'],
  sel: ['M8 9h8l1 10.5a1.5 1.5 0 0 1-1.5 1.5h-7A1.5 1.5 0 0 1 7 19.5z', '#FFFFFF', 'M10.6 6.9h.01 M13.4 6.9h.01', 'M8 9a4 4 0 0 1 8 0z', '#CFD9E2'],
  flacon: ['M9 9.5h6V19a2 2 0 0 1-2 2h-2a2 2 0 0 1-2-2z', '#DCCBF2', 'M12 6V3 M9 14h6', 'M10.3 6h3.4v3.5h-3.4z', '#FFFFFF'],
  huile: ['M6 8.5 9 4.5h5v4h4V19a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2z', '#FBEEB0', '', 'M12 11.5c1.4 1.7 2.2 2.8 2.2 3.9a2.2 2.2 0 0 1-4.4 0c0-1.1.8-2.2 2.2-3.9z', '#F0C93A'],
  miel: ['M6 9.5h12V18a3 3 0 0 1-3 3H9a3 3 0 0 1-3-3z', '#FFCB52', 'M9.6 13.3l2.4-1.4 2.4 1.4v2.8L12 17.5l-2.4-1.4z', 'M5 6h14v3.5H5z', '#FFE7A6'],
  confiture: ['M7 6.5h10a2 2 0 0 1 2 2V19a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V8.5a2 2 0 0 1 2-2z', '#F2A9A9', 'M8 3h8v3.5H8z', 'M9 11.5h6v4.5H9z', '#FFFFFF'],
  bol: ['M3 11h18a9 9 0 0 1-18 0z', '#F8CFA9', 'M13.5 11l5.5-7'],
  amande: ['M12 3c4 3.3 6 6.9 6 10.6 0 4-2.6 7.4-6 7.4s-6-3.4-6-7.4C6 9.9 8 6.3 12 3z', '#EBCBA4', 'M12 8.5V16 M9.4 11.5v3 M14.6 11.5v3'],
  noisette: ['M6.2 11c.2 5 2.5 8.8 5.8 10 3.3-1.2 5.6-5 5.8-10z', '#DDB083', 'M12 4V2.5', 'M5 11a7 7 0 0 1 14 0z', '#B98562'],
  noix: ['M12 3.5c4.6 0 8 3.7 8 8.5s-3.4 8.5-8 8.5S4 16.8 4 12s3.4-8.5 8-8.5z', '#DDBB93', 'M12 3.5v17 M8.2 8.5c1.4 1.1 1.4 2.4 0 3.5s-1.4 2.4 0 3.5 M15.8 8.5c-1.4 1.1-1.4 2.4 0 3.5s1.4 2.4 0 3.5'],
  pistache: ['M12 3.5c3.8 2 6.2 5.2 6.2 8.7s-2.4 6.6-6.2 8.3c-3.8-1.7-6.2-4.8-6.2-8.3s2.4-6.7 6.2-8.7z', '#B9D67E', '', 'M12 3.5c-3.8 2-6.2 5.2-6.2 8.7s2.4 6.6 6.2 8.3c-1.5-2.5-2.2-5.2-2.2-8.3s.7-6 2.2-8.7z M12 3.5c3.8 2 6.2 5.2 6.2 8.7s-2.4 6.6-6.2 8.3c1.5-2.5 2.2-5.2 2.2-8.3s-.7-6-2.2-8.7z', '#F1E6CC'],
  raisins: ['M6.4 10a2.6 2.6 0 1 0 5.2 0 2.6 2.6 0 1 0-5.2 0z M12.4 10a2.6 2.6 0 1 0 5.2 0 2.6 2.6 0 1 0-5.2 0z M9.4 15.2a2.6 2.6 0 1 0 5.2 0 2.6 2.6 0 1 0-5.2 0z', '#C9A2CE', 'M12 7.4V3.5 M12 4.6c1.2-.9 2.7-.9 3.9-.1'],
  graines: ['M8 4.5c2.2 1.8 2.2 5.2 0 7-2.2-1.8-2.2-5.2 0-7z M16 6c2.2 1.8 2.2 5.2 0 7-2.2-1.8-2.2-5.2 0-7z M12 13c2.2 1.8 2.2 5.2 0 7-2.2-1.8-2.2-5.2 0-7z', '#EAD7A6'],
  vanille: ['M16.8 13.2l1 2.1 2.3.3-1.7 1.6.4 2.3-2-1.1-2 1.1.4-2.3-1.7-1.6 2.3-.3z', '#FFE08A', 'M5 20.5C6 13.5 8 7.5 12 3.5 M8.5 20.5c1-4.5 2.6-8.3 5-11.5'],
  pomme: ['M12 7.5c-1.6-1.4-4-1.8-5.8-.5C3.8 8.8 3.5 12.3 4.8 15.5 6 18.4 8.2 20.5 10 20.5c.8 0 1.3-.4 2-.4s1.2.4 2 .4c1.8 0 4-2.1 5.2-5 1.3-3.2 1-6.7-1.4-8.5-1.8-1.3-4.2-.9-5.8.5z', '#F4A9A0', 'M12 7.5c0-2 .9-3.6 2.8-4.3'],
  poire: ['M12 6.5c-1.7 0-3 1.3-3 3 0 1.2-.6 2-1.5 3.2C6.5 14 6 15.2 6 16.5 6 19 8.7 21 12 21s6-2 6-4.5c0-1.3-.5-2.5-1.5-3.8-.9-1.2-1.5-2-1.5-3.2 0-1.7-1.3-3-3-3z', '#D9E8A6', 'M12 6.5V3.2 M12 3.8c1.1-.3 2.2.1 2.9 1'],
  citron: ['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z', '#FFE37A', 'M12 7.5v9 M8.1 9.75l7.8 4.5 M15.9 9.75l-7.8 4.5'],
  fraise: ['M12 7.2c3.6 0 6.5 1.9 6.5 5.3 0 4-3.5 8-6.5 8.5-3-.5-6.5-4.5-6.5-8.5 0-3.4 2.9-5.3 6.5-5.3z', '#F29C9C', 'M12 7.2c-1-1.6-2.5-2.5-4.2-2.7 M12 7.2c1-1.6 2.5-2.5 4.2-2.7 M12 7.2V3.5 M9.5 12h.01 M14.5 12h.01 M12 15.5h.01'],
  cerises: ['M4.5 16.5a3.5 3.5 0 1 0 7 0 3.5 3.5 0 1 0-7 0z M13.5 14.5a3.5 3.5 0 1 0 7 0 3.5 3.5 0 1 0-7 0z', '#EE8E8E', 'M8.3 13c.6-4 2.7-7.3 6.7-9.5 M16.8 11c-.2-3-.8-5.5-1.8-7.5 M15 3.5c1.7.1 3.2.8 4.3 2'],
  sachet: ['M6.5 8h11l1 13h-13z', '#EBD5B0', 'M9 8V5.5a3 3 0 0 1 6 0V8'],
  carton: ['M3.5 8.5h17v11a1.5 1.5 0 0 1-1.5 1.5H5a1.5 1.5 0 0 1-1.5-1.5z', '#E8CFA8', 'M3.5 8.5 6 4h12l2.5 4.5 M12 4v4.5 M9.5 13h5'],
  defaut: ['M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z', '#F3E6CB', 'M3 7.5l9 4.5 9-4.5 M12 12v9']
};
LOGOS.epi = [ICONES.farine, '#F3C95F'];
// La première règle qui correspond gagne (noms sans accents, en minuscules)
export const REGLES_LOGOS = [
  [/croissant|brioche|viennoiserie|patisserie|pain au/, 'croissant'],
  [/pepite|drops|palet|pistole/, 'pepites'],
  [/chocolat.*blanc|ivoire/, 'chocoBlanc'],
  [/chocolat.*lait|lacte/, 'chocoLait'],
  [/chocolat|couverture|praline/, 'chocoNoir'],
  [/cacao/, 'cacao'],
  [/margarine/, 'margarine'],
  [/beurre.*(tourage|plaque|feuilletage)/, 'plaque'],
  [/beurre/, 'beurre'],
  [/creme/, 'creme'],
  [/fromage|mascarpone|emmental|comte/, 'fromage'],
  [/lait.*poudre|poudre.*lait/, 'boiteLait'],
  [/lait/, 'lait'],
  [/jaune/, 'jaune'],
  [/blancs? d|oeufs?.*blanc/, 'blancOeuf'],
  [/oeufs?.*(liquide|bidon|brique)/, 'oeufLiquide'],
  [/oeuf/, 'oeuf'],
  [/\bble\b|cereale/, 'epi'],
  [/sucre.*glace/, 'sucreGlace'],
  [/cassonade|vergeoise|sucre.*(roux|brun|canne)/, 'cassonade'],
  [/sucre.*(morceau|perle|grain)/, 'morceaux'],
  [/sucre/, 'sucre'],
  [/levain/, 'levain'],
  [/levure.*(seche|chimique|sachet|instant)/, 'levureSeche'],
  [/levure/, 'levure'],
  [/huile|matieres? grasses?/, 'huile'],
  [/miel/, 'miel'],
  [/confiture|nappage|gelee|fourrage/, 'confiture'],
  [/puree|compote/, 'bol'],
  [/amande/, 'amande'],
  [/noisette/, 'noisette'],
  [/pistache/, 'pistache'],
  [/noix|fruits? secs?|pecan/, 'noix'],
  [/raisin/, 'raisins'],
  [/graine|sesame|pavot|\blin\b|tournesol|courge/, 'graines'],
  [/arome|extrait|fleur d'oranger|colorant/, 'flacon'],
  [/vanille/, 'vanille'],
  [/pomme/, 'pomme'],
  [/poire/, 'poire'],
  [/citron|orange|agrume/, 'citron'],
  [/fraise|framboise|fruits? rouges?/, 'fraise'],
  [/cerise|fruit/, 'cerises'],
  [/\bsel\b|epice|cannelle/, 'sel'],
  [/amidon|fecule|ameliorant|gluten|malt/, 'sac'],
  [/emballage|carton|boite/, 'carton'],
  [/sachet|sac a|papier/, 'sachet']
];
// Les farines : un sac par céréale (couleur), avec le numéro du type écrit dessus (45, 65, 130…)
export const TEINTES_FARINE = [[/seigle/, '#D9CEBC'], [/epeautre/, '#F3D98F'], [/sarrasin|ble noir/, '#CDC6BE'], [/mais/, '#FFE08A'], [/\briz\b/, '#FFFFFF'], [/chataigne/, '#DBB590'], [/complete?|integrale?|t ?1[15]0/, '#DFC29A']];
export const EPI_DU_SAC = 'M12 13.8c-1.3 0-2-.7-2-2 1.3 0 2 .7 2 2z M12 13.8c1.3 0 2-.7 2-2-1.3 0-2 .7-2 2z M12 16.8c-1.3 0-2-.7-2-2 1.3 0 2 .7 2 2z M12 16.8c1.3 0 2-.7 2-2-1.3 0-2 .7-2 2z M12 18.6v-4.6';

/**
 * Choisit le logo d'un produit à partir de son nom.
 * Même règle que logoProduit() de la démo : pour une farine, un sac teinté selon
 * la céréale, avec le numéro du type écrit dessus (45, 65, 130...) ; sinon la
 * première règle de REGLES_LOGOS qui correspond.
 * @param {string} nom nom du produit, tel qu'il est affiché
 * @returns {{cle: string, dessin: Array, teinte: string|null, numero: string|null}}
 */
export function choisirLogo(nom) {
  // Même normalisation que la démo : minuscules, « œ » devient « oe », sans accents
  const n = String(nom || '').toLowerCase().replace(/œ/g, 'oe').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
  let cle = 'defaut'
  let teinte = null
  let numero = null
  if (/farine|gruau/.test(n)) {
    cle = 'sacFarine'
    numero = (n.match(/\bt ?(\d{2,3})\b/) || [])[1] || null
    const trouvee = TEINTES_FARINE.find((t) => t[0].test(n))
    if (trouvee) teinte = trouvee[1]
  } else {
    const regle = REGLES_LOGOS.find((r) => r[0].test(n))
    if (regle) cle = regle[1]
  }
  return { cle, dessin: LOGOS[cle], teinte, numero }
}
