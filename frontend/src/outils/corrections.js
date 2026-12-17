/*
  Corrections des lignes lues par l'IA, sur l'écran Valider (ticket #21).

  Repris de la partie « Corrections de lignes » de la démo des CMO
  (mini-app/index.html, lignes 3465 à 3495). Le boulanger peut, pour une
  ligne :
    - donner la contenance d'une unité (sac de 25 kg, brique de 1 L...) ;
    - corriger le montant HT imprimé ;
    - ignorer la ligne (livraison, consigne : ce n'est pas un produit).
  Le prix au kilo (ou au litre, ou à la pièce) est alors recalculé.

  Choix : ce calcul est fait par le code, jamais par l'IA, pour qu'un prix
  affiché soit toujours vérifiable à la main.
*/

// Formats courants proposés en un clic : [libellé, contenance, unité]
export const FORMATS = [
  ['Sac 25\u00A0kg', 25, 'kg'],
  ['Plaque 2\u00A0kg', 2, 'kg'],
  ['Bidon 10\u00A0L', 10, 'L'],
  ['Brique 1\u00A0L', 1, 'L'],
  ['1\u00A0kg', 1, 'kg'],
  ['À la pièce', null, 'piece'],
]

// Conversion vers le kilo ou le litre (même coefficient : on compare des prix au kg ou au L)
export const VERS_KG = { kg: 1, g: 0.001, L: 1, cL: 0.01, mL: 0.001 }

/** Lit un nombre saisi à la française (« 2,5 ») ; NaN si la saisie n'en est pas un. */
function lireNombre(v) {
  return Number(String(v ?? '').replace(',', '.'))
}

/**
 * Prix de la ligne après la correction « c » du boulanger, ou null si la
 * correction ne permet pas encore de le calculer.
 * Formule : montant HT / (quantité × contenance d'une unité × unités par colis).
 * Renvoie { prix, unite } avec unite « kg », « L » ou « unite ».
 */
export function prixApresCorrection(l, c) {
  if (!c || c.ignorer) return null
  const q = Number(l.quantite)
  const n = Number(l.nb_unites_par_colis) || 1
  const montantSaisi = c.montant_ht !== undefined && c.montant_ht !== ''
  const mt = montantSaisi ? lireNombre(c.montant_ht) : Number(l.montant_ht)
  // Contenance d'une unité, ramenée en kg ou en L
  let base = c.unite === 'piece' ? 1 : lireNombre(c.contenance) > 0 && VERS_KG[c.unite] ? lireNombre(c.contenance) * VERS_KG[c.unite] : null
  if (base === null && !montantSaisi) return null
  // Seul le montant est corrigé : on garde la contenance lue sur le document
  if (base === null) {
    const uniteLue = { g: 'g', kg: 'kg', l: 'L', cl: 'cL', ml: 'mL' }[String(l.unite_contenance || '').toLowerCase()]
    base = l.unite_base === 'unite' ? 1 : Number(l.poids_ou_volume_unitaire) > 0 ? Number(l.poids_ou_volume_unitaire) * (VERS_KG[uniteLue] || 1) : null
  }
  if (!base) return null
  const p = q > 0 && isFinite(mt) ? mt / (q * base * n) : Number(l.prix_unitaire_ht) / (base * n)
  if (!isFinite(p) || p <= 0) return null
  const uniteFinale = c.unite === 'piece' ? 'unite' : c.unite === 'kg' || c.unite === 'g' ? 'kg' : c.unite ? 'L' : l.unite_base
  return { prix: p, unite: uniteFinale }
}

/**
 * Corrections d'un document, dans la forme attendue par le serveur :
 * [{ i, ignorer } ou { i, contenance, unite, montant_ht }]. « i » est le
 * numéro de la ligne dans le document. Les corrections vides sont retirées.
 */
export function correctionsAEnvoyer(toutes) {
  return Object.keys(toutes || {})
    .map((i) => {
      const c = toutes[i]
      if (c.ignorer) return { i: Number(i), ignorer: true }
      const x = { i: Number(i) }
      if (c.unite === 'piece') x.unite = 'piece'
      else if (lireNombre(c.contenance) > 0) {
        x.contenance = lireNombre(c.contenance)
        x.unite = c.unite || 'kg'
      }
      if (c.montant_ht !== undefined && c.montant_ht !== '' && isFinite(Number(c.montant_ht))) x.montant_ht = Number(c.montant_ht)
      return x
    })
    .filter((x) => x.ignorer || x.unite || x.montant_ht !== undefined)
}
