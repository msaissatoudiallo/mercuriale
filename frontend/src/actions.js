/*
  Actions du boulanger qui partent vers le serveur (ticket #21).

  Reprend la partie « Actions serveur » de la démo des CMO (mini-app/index.html,
  lignes 3323 à 3463). Pour l'instant, seul le mode démo est branché : chaque
  action modifie les données de démo, après un petit délai (220 ms) qui imite
  le temps de réponse d'un serveur, comme dans la démo. Les appels à notre API
  FastAPI arriveront avec les tickets du backend (#19 pour la validation, #31
  pour les décisions).

  Choix : regrouper les actions dans un seul fichier, pour que les écrans ne
  sachent pas s'ils parlent à la démo ou au vrai serveur.
*/

import { MODE_DEMO, annoncer, cloner, demoRecalculerSemaine, donneesDemo, etat, publierDemo, reafficher } from './etat.js'
import { correctionsAEnvoyer } from './outils/corrections.js'
import { eur } from './outils/formats.js'

// Délai qui imite la réponse d'un serveur en mode démo (même valeur que la démo)
const DELAI_DEMO = 220

/**
 * Répond à un document ou à un message.
 *   - reponse « vu » : le message (document déjà enregistré, point de la
 *     semaine...) est lu, il disparaît d'Aujourd'hui ;
 *   - sinon (« valider » ou « refuser ») : le document quitte la liste « À valider ».
 * « extra » porte, pour une validation, les corrections du boulanger et la
 * date corrigée : la démo les ignore, notre API les recevra (ticket #19).
 * Renvoie une promesse, résolue quand la réponse est enregistrée.
 * Repris de repondre() de la démo.
 */
export function repondre(id, reponse, extra = null) {
  if (MODE_DEMO) {
    return new Promise((resolve) => {
      setTimeout(() => {
        const demo = donneesDemo()
        if (reponse === 'vu') {
          demo.infos = (demo.infos || []).filter((m) => String(m.id) !== String(id))
          if (demo.resume_semaine && String(demo.resume_semaine.id) === String(id)) demo.resume_semaine = null
        } else {
          demo.a_valider = (demo.a_valider || []).filter((v) => String(v.id) !== String(id))
        }
        publierDemo()
        resolve({ ok: true })
      }, DELAI_DEMO)
    })
  }
  // Pas encore d'API : on le dit clairement plutôt que de faire semblant
  return Promise.reject(new Error("API pas encore branchée (tickets #19 et #31)"))
}

/**
 * Enregistre la décision du boulanger sur une alerte : « Négocier »,
 * « Changer de fournisseur » ou « Garder ». Une seule décision par alerte ;
 * « changer » vaut vrai quand il change d'avis.
 * En mode démo : l'alerte quitte « À décider », la décision s'ajoute en tête
 * des « Dernières décisions », et l'écran affiche « C'est noté ».
 * Rien n'est jamais envoyé au fournisseur. Repris de envoyerDecision() de la démo.
 * Renvoie une promesse, rejetée si la décision n'a pas pu être enregistrée.
 */
export function envoyerDecision(alerte, choix, changer) {
  if (MODE_DEMO) {
    return new Promise((resolve) => {
      setTimeout(() => {
        const demo = donneesDemo()
        const aujourdhui = new Date().toISOString().slice(0, 10)
        demo.a_decider = (demo.a_decider || []).filter((x) => String(x.id) !== String(alerte.id))
        demo.decisions = (demo.decisions || []).filter((x) => String(x.alerte_id) !== String(alerte.id))
        demo.decisions.unshift({ decision_id: Date.now(), alerte_id: alerte.id, produit: alerte.produit, fournisseur: alerte.fournisseur, choix, date: aujourdhui, alerte: cloner(alerte) })
        demoRecalculerSemaine()
        publierDemo()
        etat.resultats[alerte.id] = { choix, alerte: cloner(alerte) }
        etat.copie = false
        reafficher()
        annoncer('Décision enregistrée : ' + choix)
        resolve({ ok: true })
      }, DELAI_DEMO)
    })
  }
  return Promise.reject(new Error("API pas encore branchée (ticket #31)"))
}

/**
 * Envoie la réponse du boulanger sur un document lu : « valider » (avec ses
 * corrections et la date corrigée) ou « refuser ». « reprendre » vaut vrai
 * quand il refuse pour reprendre une photo floue.
 * Pendant l'envoi, etat.validations[id] vaut { statut: 'envoi' } ; ensuite
 * « validee » ou « refusee », et l'écran Valider affiche la réponse.
 * Repris de envoyerValidation() de la démo. Renvoie une promesse, rejetée
 * si la réponse n'a pas pu être envoyée (l'écran affiche alors l'erreur).
 */
export function envoyerValidation(id, reponse, reprendre = false) {
  etat.sheet = null
  etat.validations[id] = { statut: 'envoi' }
  const extra = reponse === 'valider' ? { corrections: correctionsAEnvoyer(etat.corrections[id]), date_document: etat.dates[id] || null } : null
  return repondre(id, reponse, extra)
    .then(() => {
      etat.validations[id] = { statut: reponse === 'valider' ? 'validee' : 'refusee', deja: false, expiree: false, reprendre }
      reafficher()
      annoncer(reponse === 'valider' ? 'Lecture validée.' : 'Lecture refusée.')
    })
    .catch((e) => {
      delete etat.validations[id]
      throw e
    })
}

/**
 * Aperçu fictif d'un document en mode démo : une image SVG qui ressemble à
 * une facture, avec le fournisseur, le numéro et les premières lignes.
 * Repris de demoCreerApercuUrl() de la démo. Renvoie une adresse temporaire
 * (à libérer avec URL.revokeObjectURL, voir libererApercus dans etat.js).
 */
function demoCreerApercuUrl(v) {
  // Les caractères < > & casseraient le SVG : on les retire
  const propre = (s) => String(s).replace(/[<>&]/g, '')
  const lignesSvg = (v && v.lignes ? v.lignes : []).slice(0, 6).map((l, idx) => {
    const y = 178 + idx * 34
    const lib = propre(String(l.libelle_exact || l.produit || '').slice(0, 32))
    const mt = l.montant_ht !== null && l.montant_ht !== undefined ? eur(l.montant_ht) : '-'
    return '<text x="36" y="' + y + '" font-family="monospace" font-size="13" fill="#141418">' + lib + '</text>' +
      '<text x="524" y="' + y + '" text-anchor="end" font-family="monospace" font-size="13" fill="#141418">' + mt + '</text>'
  }).join('')
  const fourn = propre((v && v.fournisseur) || 'Fournisseur')
  const num = propre((v && v.numero_document) || 'DEMO-001')
  const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 440">' +
    '<rect width="560" height="440" fill="#FFFFFF"/>' +
    '<rect x="20" y="20" width="520" height="400" rx="12" fill="#FAF9F5" stroke="#E8E4DC"/>' +
    '<text x="36" y="64" font-family="sans-serif" font-size="22" font-weight="bold" fill="#141418">' + fourn + '</text>' +
    '<text x="36" y="90" font-family="monospace" font-size="13" fill="#5C5B66">Document n° ' + num + ' · Aperçu démo</text>' +
    '<line x1="36" y1="112" x2="524" y2="112" stroke="#D5D0C6"/>' +
    '<text x="36" y="140" font-family="sans-serif" font-size="12" font-weight="bold" fill="#5C5B66">DÉSIGNATION</text>' +
    '<text x="524" y="140" text-anchor="end" font-family="sans-serif" font-size="12" font-weight="bold" fill="#5C5B66">MONTANT HT</text>' +
    lignesSvg +
    '<text x="36" y="395" font-family="sans-serif" font-size="12" fill="#666570">Fournil Varenne · Document fictif (mode démo)</text></svg>'
  return URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' }))
}

/**
 * Bouton « Voir le document envoyé » : ouvre ou ferme l'aperçu. Au premier
 * clic, l'aperçu est chargé (statut « charge », puis « ok » ou « erreur »).
 * Repris de basculerApercu() de la démo ; l'appel au vrai serveur arrivera
 * avec le ticket #19.
 */
export function basculerApercu(id) {
  const a = etat.apercus[id]
  if (a && a.statut !== 'erreur') {
    a.ouvert = !a.ouvert
    return
  }
  etat.apercus[id] = { statut: 'charge', ouvert: true }
  if (MODE_DEMO) {
    const v = etat.donnees && (etat.donnees.a_valider || []).find((x) => String(x.id) === String(id))
    setTimeout(() => {
      etat.apercus[id] = { statut: 'ok', ouvert: true, url: demoCreerApercuUrl(v), pdf: false }
    }, 200)
    return
  }
  etat.apercus[id] = { statut: 'absent', ouvert: true }
}
