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

import { MODE_DEMO, donneesDemo, publierDemo } from './etat.js'

// Délai qui imite la réponse d'un serveur en mode démo (même valeur que la démo)
const DELAI_DEMO = 220

/**
 * Répond à un document ou à un message.
 *   - reponse « vu » : le message (document déjà enregistré, point de la
 *     semaine...) est lu, il disparaît d'Aujourd'hui ;
 *   - sinon (« valider » ou « refuser ») : le document quitte la liste « À valider ».
 * Renvoie une promesse, résolue quand la réponse est enregistrée.
 * Repris de repondre() de la démo.
 */
export function repondre(id, reponse) {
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
