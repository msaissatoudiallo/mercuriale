/*
  Appels à notre serveur FastAPI (ticket #8).

  Pour l'instant, un seul appel : GET /health, qui dit si le serveur répond.
  Le résultat est rangé dans etat.api et affiché dans le bandeau du haut
  (« API OK » ou un message clair).

  Choix : tous les appels au serveur passeront par ce fichier (les routes des
  tickets #19 et #31 s'y ajouteront). Ainsi l'adresse du serveur, le délai
  d'attente et les messages d'erreur sont écrits à un seul endroit.
*/

import { API_URL, etat } from './etat.js'

// Délai avant de dire « le serveur se réveille ». Choix : 4 secondes, car un
// serveur éveillé répond en moins d'une seconde ; au-delà, c'est presque
// toujours la mise en veille de Render (offre gratuite).
const DELAI_REVEIL_MS = 4000

// Délai maximum avant d'abandonner. Choix : 75 secondes, car Render indique
// qu'un serveur gratuit met « environ une minute » à se réveiller : on laisse
// cette minute, plus une marge.
const DELAI_MAX_MS = 75000

/**
 * Vérifie que le serveur répond, en appelant GET /health.
 *
 * Met à jour etat.api, que le bandeau du haut affiche :
 *   - 'non-configuree' : aucune adresse VITE_API_URL (rien n'est appelé) ;
 *   - 'verif'          : appel en cours ;
 *   - 'reveil'         : appel en cours depuis plus de 4 s (serveur en veille) ;
 *   - 'ok'             : le serveur a répondu {"status": "ok"} ;
 *   - 'erreur'         : pas de réponse, ou une réponse inattendue.
 * En cas d'erreur, etat.apiMessage contient une phrase compréhensible par le
 * boulanger (critère du ticket #8 : « un message d'erreur compréhensible »).
 *
 * Retourne une promesse, qui ne lève jamais d'erreur : l'appelant n'a rien à
 * gérer, tout passe par etat.
 */
export async function verifierApi() {
  if (!API_URL) {
    etat.api = 'non-configuree'
    etat.apiMessage = ''
    return
  }

  etat.api = 'verif'
  etat.apiMessage = ''

  // AbortController : permet d'arrêter l'appel s'il dure trop longtemps
  // (fetch n'a pas de délai maximum à lui seul)
  const controleur = new AbortController()
  const minuterieReveil = setTimeout(() => {
    if (etat.api === 'verif') etat.api = 'reveil'
  }, DELAI_REVEIL_MS)
  const minuterieMax = setTimeout(() => controleur.abort(), DELAI_MAX_MS)

  try {
    // cache: 'no-store' : on veut l'état du serveur maintenant, pas une
    // réponse gardée en mémoire par le navigateur
    const reponse = await fetch(`${API_URL}/health`, { signal: controleur.signal, cache: 'no-store' })
    if (!reponse.ok) {
      etat.api = 'erreur'
      etat.apiMessage = `Le serveur a répondu avec une erreur (code ${reponse.status}). Réessayez dans un instant.`
      return
    }
    const corps = await reponse.json()
    if (corps && corps.status === 'ok') {
      etat.api = 'ok'
    } else {
      etat.api = 'erreur'
      etat.apiMessage = "Le serveur a répondu, mais pas comme prévu. Vérifiez l'adresse VITE_API_URL."
    }
  } catch (erreur) {
    etat.api = 'erreur'
    // Deux cas distincts, pour aider à corriger :
    // - AbortError : on a nous-mêmes arrêté l'appel après 75 s ;
    // - sinon (TypeError « Failed to fetch ») : serveur arrêté, mauvaise
    //   adresse, ou adresse des écrans absente de FRONTEND_URL (CORS). Le
    //   navigateur ne dit pas lequel, par sécurité : on cite les trois.
    etat.apiMessage =
      erreur && erreur.name === 'AbortError'
        ? "Le serveur ne répond pas depuis plus d'une minute. Réessayez plus tard."
        : 'Impossible de joindre le serveur : il est peut-être arrêté. Réessayez dans un instant.'
    // Détail technique pour le développeur, dans la console du navigateur
    console.warn(`[Mercuriale] /health injoignable (${API_URL}) :`, erreur)
  } finally {
    clearTimeout(minuterieReveil)
    clearTimeout(minuterieMax)
  }
}
