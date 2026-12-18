/*
  Appels à notre serveur FastAPI (ticket #8).

  GET /health dit si le serveur répond : le résultat est rangé dans etat.api
  et affiché dans le bandeau du haut (« API OK » ou un message clair).
  Les autres routes (#19 documents, #31 alertes et décisions, #58 prix)
  passent par appelerApi(), plus bas.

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

// ---------- Appels aux routes de l'application (#19, #31, #58) ----------

// Délai maximum d'un appel. Choix : le même que /health (75 s), car le premier
// appel après la mise en veille de Render peut attendre le réveil du serveur.
const DELAI_APPEL_MS = DELAI_MAX_MS

/**
 * Erreur d'un appel au serveur, avec son code (404, 409, 503...) et une
 * phrase que l'écran peut afficher telle quelle.
 * statut vaut 0 si le serveur n'a pas répondu du tout (coupure, veille...).
 */
export class ErreurApi extends Error {
  constructor(message, statut) {
    super(message)
    this.name = 'ErreurApi'
    this.statut = statut
  }
}

/**
 * Appelle une route du serveur et renvoie sa réponse JSON.
 *
 * Paramètres :
 *   chemin  : '/alertes', '/documents/12'...
 *   methode : 'GET' (par défaut) ou 'POST' ;
 *   json    : objet envoyé en JSON (validation, décision...) ;
 *   fichier : photo ou PDF envoyé tel quel (route d'envoi des documents, #19).
 * Lève ErreurApi. Choix : le message vient du serveur quand il en donne un
 * (champ « detail » de FastAPI, déjà écrit pour le boulanger), sinon une
 * phrase simple selon le cas.
 */
export async function appelerApi(chemin, { methode = 'GET', json = undefined, fichier = undefined } = {}) {
  if (!API_URL) throw new ErreurApi("L'adresse du serveur n'est pas réglée (VITE_API_URL).", 0)
  const options = { method: methode, cache: 'no-store', headers: {} }
  if (json !== undefined) {
    options.headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(json)
  } else if (fichier) {
    // Choix : le fichier part brut (pas de formulaire) : le serveur le lit tel
    // quel et en devine le type à partir de son contenu (routes_documents.py)
    options.headers['Content-Type'] = fichier.type || 'application/octet-stream'
    options.body = fichier
  }
  const controleur = new AbortController()
  const minuterie = setTimeout(() => controleur.abort(), DELAI_APPEL_MS)
  options.signal = controleur.signal
  let reponse
  try {
    reponse = await fetch(API_URL + chemin, options)
  } catch (erreur) {
    console.warn(`[Mercuriale] ${methode} ${chemin} injoignable :`, erreur)
    throw new ErreurApi('Le serveur ne répond pas. Vérifiez la connexion, puis réessayez.', 0)
  } finally {
    clearTimeout(minuterie)
  }
  let corps = null
  try {
    corps = await reponse.json()
  } catch {
    corps = null // réponse sans JSON : on garde le message par défaut
  }
  if (!reponse.ok) {
    const detail = corps && typeof corps.detail === 'string' ? corps.detail : null
    throw new ErreurApi(detail || `Le serveur a répondu avec une erreur (code ${reponse.status}). Réessayez dans un instant.`, reponse.status)
  }
  return corps
}

/**
 * Lit les données de tous les écrans, dans la forme des données de démo
 * (demo/donnees.js) : les écrans n'ont ainsi rien à changer.
 *   - /alertes (#31) : semaine, a_decider, decisions ;
 *   - /documents (#19) : les documents lus, à valider ; ceux dont la lecture a
 *     échoué deviennent des messages (infos) ;
 *   - /prix (#58) : Mes prix. Choix : facultatif, pour que les autres écrans
 *     marchent même si cette route n'est pas encore en ligne.
 * Lève ErreurApi si /alertes ou /documents ne répond pas.
 */
export async function lireDonneesServeur() {
  const [alertes, documents, prix, historique] = await Promise.all([
    appelerApi('/alertes'),
    appelerApi('/documents'),
    appelerApi('/prix').catch((erreur) => {
      console.warn('[Mercuriale] /prix indisponible, Mes prix reste vide :', erreur.message)
      return null
    }),
    // Historique, onglets Factures et Devis (#67) : comme /prix, une panne ne bloque pas le reste
    appelerApi('/historique').catch((erreur) => {
      console.warn('[Mercuriale] /historique indisponible, onglets Factures et Devis vides :', erreur.message)
      return null
    }),
  ])
  const liste = (documents && documents.documents) || []
  return {
    ...alertes,
    // « type_a_confirmer » aussi : le document est lu. S'il n'a pas été confirmé
    // dans le Scanner, le boulanger le valide avec le type qu'il avait choisi.
    a_valider: liste.filter((d) => d.etat === 'a_valider' || d.etat === 'type_a_confirmer'),
    infos: liste.filter((d) => d.etat === 'erreur').map((d) => ({
      id: d.id,
      genre: 'illisible',
      message: (d.nom_fichier ? d.nom_fichier + ' : ' : '') + (d.message || 'Lecture impossible. Renvoyez le document.'),
    })),
    // Documents encore en lecture : etat.js recharge tout seul tant qu'il y en a
    en_lecture: liste.filter((d) => d.etat === 'lecture').length,
    resume_semaine: null, // pas encore calculé par le serveur
    prix: (prix && prix.prix) || [],
    marche: (prix && prix.marche) || null,
    historique: historique || { factures: [], devis: [] },
  }
}
