/*
  Mise en forme des nombres, prix, dates et noms (ticket #21).

  Source : démo des CMO, mini-app/index.html du dépôt https://github.com/kevin91420/mercuriale
  (commit dde81a1, identique à la version en ligne le 16/12/2026), lignes 2869 à 2915.
  Choix : fonctions recopiées telles quelles, pour que les textes affichés soient
  identiques à ceux de la démo (espace insécable avant « € » et « % », signe
  moins typographique, dates à la française). Seul changement : « export »
  devant chaque fonction, pour les utiliser dans les composants Vue.
*/

/** Colle « % » et « € » au mot précédent (espace insécable), pour qu'ils ne partent jamais seuls à la ligne. */
export function sansOrphelin(s) {
  return String(s || '').replace(/\s+([%€])/g, '\u00A0$1');
}
/** Prix en euros à la française : 9.3 donne « 9,30 € » (d = nombre de décimales, 2 par défaut). */
export function eur(n, d) {
  return Number(n).toFixed(d === undefined ? 2 : d).replace('.', ',') + '\u00A0€';
}
/** Montant arrondi à l'euro, avec séparateur de milliers : 1240.6 donne « 1 241 € ». */
export function eur0(n) {
  return Math.round(Number(n)).toLocaleString('fr-FR') + '\u00A0€';
}
/** Nombre avec une virgule décimale : 13.4 donne « 13,4 ». */
export function nb(n) { return String(n).replace('.', ','); }
/** Pourcentage signé : +13,4 % ou −2,1 % (vrai signe moins typographique, comme la démo). */
export function signe(n) {
  n = Number(n);
  return (n > 0 ? '+' : n < 0 ? '−' : '') + nb(Math.abs(n)) + '\u00A0%';
}
/** Nom d'unité affiché : « unite » (valeur en base) devient « unité ». */
export function unite(u) { return u === 'unite' ? 'unité' : u; }
/** Prix par unité : 9.3 et « kg » donnent « 9,30 €/kg ». */
export function prixU(n, u) { return eur(n) + '/' + unite(u); }
/** Date ISO (2026-11-14) en date française (14/11/2026). */
export function dateFr(s) { return s ? String(s).slice(0, 10).split('-').reverse().join('/') : ''; }
/** Date ISO en jour et mois seulement : 2026-11-14 donne « 14/11 ». */
export function dateCourte(s) {
  if (!s) return '';
  var p = String(s).slice(0, 10).split('-');
  return p[2] + '/' + p[1];
}
/** Date ISO en toutes lettres : 2026-11-14 donne « le 14 novembre ». */
export function moisDe(s) {
  if (!s) return '';
  var m = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
  var p = String(s).slice(0, 10).split('-');
  return 'le ' + Number(p[2]) + ' ' + m[Number(p[1]) - 1];
}
/** Nom de fournisseur raccourci (« Grossiste Leduc » devient « Leduc »), pour les petits espaces. */
export function court(nom) {
  return String(nom || '').replace(/^(Grossiste|Crèmerie du|Crèmerie|Moulins de la|Moulin de la|Moulin de|Cash Pro)\s+/i, '');
}
/** Liste de produits en français courant : « Beurre, sucre et crème » (sans les taux ni « UHT »). */
export function listeNaturelle(noms) {
  var n = noms.map(function (x, i) {
    var s = String(x).replace(/\s+\d+([.,]\d+)?\s*%.*$/, '').replace(/\s+UHT\b/i, '').trim();
    return i === 0 ? s : s.charAt(0).toLowerCase() + s.slice(1);
  });
  if (!n.length) return '';
  if (n.length === 1) return n[0];
  return n.slice(0, -1).join(', ') + ' et ' + n[n.length - 1];
}
/** Vrai si un document à valider est signalé suspect (avertissement ou ligne en doute « suspect »). */
export function estSuspect(v) {
  if (!v) return false;
  if (v.avertissement && /suspect|piég|caché/i.test(String(v.avertissement))) return true;
  return (v.lignes || []).some(function (l) { return l.doute && /suspect/i.test(String(l.motif_doute || '')); });
}
/** Vrai sur téléphone : même seuil que la démo, moins de 900 px de large. */
export function estMobile() { return window.innerWidth < 900; }

/**
 * Sous-titre d'une alerte dans les listes. Repris de sousTitreAlerte() de la démo :
 *   - une hausse : « 8,20 → 9,30 €/kg (+13,4 %) » ;
 *   - sinon, moins cher ailleurs : « Moins cher chez Bocage : 4,48 €/L » ;
 *   - sinon, le prix seul.
 */
export function sousTitreAlerte(a) {
  var u = unite(a.unite);
  if (Number(a.variation_pct) > 0 && a.ancien_prix !== null) {
    return nb(Number(a.ancien_prix).toFixed(2)) + ' → ' + nb(Number(a.nouveau_prix).toFixed(2)) + '\u00A0€/' + u + ' (' + signe(a.variation_pct) + ')';
  }
  if (a.fournisseur_moins_cher) {
    return 'Moins cher chez ' + court(a.fournisseur_moins_cher) + ' : ' + nb(Number(a.prix_moins_cher).toFixed(2)) + '\u00A0€/' + u;
  }
  return nb(Number(a.nouveau_prix).toFixed(2)) + '\u00A0€/' + u;
}

/**
 * Écart en euros entre l'ancien et le nouveau prix d'une alerte :
 * « +1,10 €/kg ». Null si l'ancien prix est inconnu ou si l'écart est nul.
 * Repris de ecartEnEuros() de la démo des CMO (17/12/2026).
 */
export function ecartEnEuros(a) {
  if (a.ancien_prix === null || a.ancien_prix === undefined) return null;
  return ecartSigne(Number(a.nouveau_prix) - Number(a.ancien_prix), a.unite);
}
/** Écart de prix signé, par unité : 1.1 et « kg » donnent « +1,10 €/kg ». Null sous un demi-centime. */
export function ecartSigne(e, u) {
  return Math.abs(e) >= 0.005 ? (e > 0 ? '+' : '−') + prixU(Math.abs(e), u) : null;
}

/**
 * L'alerte d'un produit, pour les boutons des listes : celle qui attend une
 * décision, sinon celle de sa décision la plus récente. Renvoie
 * { alerte, id, choix } (choix null si rien n'est décidé), ou null.
 * Repris de suiviDuProduit() de la démo des CMO (17/12/2026).
 */
export function suiviDuProduit(d, produit) {
  var a = (d.a_decider || []).find(function (x) { return x.produit === produit; });
  if (a) return { alerte: a, id: a.id, choix: null };
  var x = (d.decisions || []).filter(function (y) { return y.produit === produit && y.alerte; })
    .sort(function (m, n) { return String(n.date).localeCompare(String(m.date)) || Number(n.decision_id) - Number(m.decision_id); })[0];
  return x ? { alerte: x.alerte, id: x.alerte_id, choix: x.choix } : null;
}

/**
 * Fait défiler la page jusqu'à un élément, en douceur sauf si l'utilisateur
 * a demandé moins d'animations. Repris de defiler() de la démo.
 */
export function defiler(cible, bloc) {
  if (!cible) return;
  var reduit = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  cible.scrollIntoView({ behavior: reduit ? 'auto' : 'smooth', block: bloc || 'start' });
}

/**
 * Libellé d'un type de document : « Facture », « Devis » ou « Tarif ».
 * La démo des CMO ne connaissait que facture et tarif ; nous ajoutons le
 * devis, puisque le Scanner a maintenant deux entrées (décision du call CMO).
 */
export function libelleTypeDoc(type) {
  return type === 'facture' ? 'Facture' : type === 'devis' ? 'Devis' : 'Tarif';
}
