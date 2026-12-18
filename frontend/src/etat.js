/*
  État partagé de l'application : les données affichées et ce que le
  boulanger est en train de faire (ticket #21).

  Reprend l'objet « etat » de la démo des CMO (mini-app/index.html, lignes
  2515 à 2545), en version réactive : quand une valeur change, Vue redessine
  tout seul les écrans qui l'utilisent. Avant, la démo appelait afficher()
  après chaque changement.

  Choix : un simple objet reactive() de Vue plutôt qu'une bibliothèque comme
  Pinia. L'application a un seul état, petit, et ce choix évite une dépendance
  de plus à installer et à expliquer.
*/

import { reactive } from 'vue'
import { lireDonneesServeur } from './api.js'
import { DONNEES_DEMO } from './demo/donnees.js'

// Nom de la boulangerie affiché dans la barre latérale. Fixe tant qu'il n'y a
// pas de comptes : il viendra du compte connecté plus tard.
export const BOULANGERIE = 'Fournil Varenne'

// Adresse de notre serveur FastAPI (ticket #8), lue dans frontend/.env en
// local et dans les réglages de Render en ligne. Vide si elle n'est pas réglée.
// Choix : on retire les espaces et la barre finale, pour que
// « http://localhost:8000/ » donne bien « http://localhost:8000/health ».
// Attention : une variable VITE_ est recopiée dans le code envoyé au
// navigateur, donc visible par tous. Jamais de clé ici, seulement une adresse.
export const API_URL = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '')

// Vrai quand le serveur sait fournir les vraies données (alertes, prix,
// documents). Faux jusqu'au branchement des écrans : sans ça, régler
// VITE_API_URL coupait la démo et les écrans restaient vides (remarque
// d'Aïssatou sur la PR #43). Vrai depuis que les routes existent : #19
// (documents), #31 (alertes et décisions), #58 (prix).
const DONNEES_DU_SERVEUR = true

// Mode démo : données fictives des CMO. Actif tant que le serveur ne fournit
// pas les données, s'il n'y a pas d'adresse d'API, ou si l'adresse de la page
// contient ?demo=1 comme dans la démo des CMO.
// Choix : l'adresse de l'API et le mode démo sont séparés. On peut ainsi
// vérifier que le serveur répond (« API OK ») tout en gardant la démo.
export const MODE_DEMO =
  !DONNEES_DU_SERVEUR || !API_URL || new URLSearchParams(window.location.search).get('demo') === '1'

/**
 * Copie profonde d'un objet de données (même technique que la démo).
 * Choix : on ne modifie jamais DONNEES_DEMO directement, pour pouvoir
 * « réinitialiser » la démo en repartant de l'original.
 */
export function cloner(o) {
  return JSON.parse(JSON.stringify(o))
}

/**
 * Remet l'écran Scanner dans son état de départ (aucun fichier choisi).
 * Utilisé au démarrage et quand on réinitialise la démo.
 */
function scanDeDepart() {
  // type : « facture » ou « devis », choisi par le boulanger en haut du Scanner
  // statut : choix (départ), pret (aperçu), envoi, envoye, lot (plusieurs fichiers)
  return { type: 'facture', origine: null, fichier: null, apercu: null, statut: 'choix', erreur: null, lot: null, lotEnCours: false, lotFini: false, suivi: null }
}

// L'état lui-même : mêmes champs que la démo, pour reprendre ses écrans tels quels
export const etat = reactive({
  donnees: null, // réponse du serveur (ou données de démo) : alertes, prix, documents...
  erreur: null, // message si le serveur ne répond pas
  api: 'non-configuree', // état de la connexion au serveur (#8) : non-configuree, verif, reveil, ok, erreur (voir api.js)
  apiMessage: '', // message clair quand api vaut 'erreur'
  chargement: false, // vrai pendant un chargement
  majA: null, // heure de la dernière mise à jour
  acces: false, // vrai s'il faut afficher l'écran d'accès
  filtre: 'tout', // filtre de l'écran Mes prix
  ongletHistorique: 'decisions', // onglet de l'Historique : decisions, factures ou devis (#67)
  recherchePrix: '', // recherche de l'écran Mes prix
  toutVoir: false, // Mes prix : afficher tous les produits
  toutMarche: false, // Mes prix : afficher tout le marché
  voirFamilles: false, // Mes prix : afficher les familles du marché
  validations: {}, // Valider : réponses en cours, par document
  corrections: {}, // Valider : corrections du boulanger, par document puis par ligne
  dates: {}, // Valider : date du document corrigée, par document
  apercus: {}, // Valider : aperçus des documents (photo ou PDF)
  resultats: {}, // Décision : décision qu'on vient de prendre, par alerte
  copie: false, // Décision : vrai juste après avoir copié le message
  detailsOuverts: {}, // dépliants ouverts, pour les garder ouverts après un nouveau rendu
  sheet: null, // feuille du bas ouverte (correction d'une ligne, changer de fournisseur)
  pied: null, // plateau d'action en bas de l'écran (Décision, Valider) : { court: vrai/faux }, ou null
  mobile: window.innerWidth < 900, // vrai sur téléphone (moins de 900 px), mis à jour par la coque
  annonce: '', // phrase lue par les lecteurs d'écran (zone « live »)
  origineRetour: '#/', // Décision : écran où revient le bouton Retour
  directe: null, // Décision : choix fait depuis une liste, { id, choix }, enregistré à l'arrivée sur l'écran (#49)
  venuDeDecision: null, // Décision : id de l'alerte dont on a ouvert « Changer d'avis » (le retour défait cette étape)
  reaffichage: 0, // augmente quand un écran change sans changer d'adresse (après une décision) : la coque rejoue l'entrée
  heroAnimeFait: false, // Aujourd'hui : vrai une fois le compteur « à gagner » animé
  dernierHeroMontant: null, // Aujourd'hui : montant affiché la dernière fois (le compteur repart de lui)
  fichiersDeposes: null, // fichiers glissés sur la barre latérale, à reprendre par le Scanner
  scan: scanDeDepart(), // écran Scanner
})

/**
 * Demande à la coque de rejouer l'entrée de l'écran, comme après un
 * changement de page, alors que l'adresse ne change pas. Exemple : après une
 * décision, l'écran Décision devient « C'est noté ». La démo appelait
 * afficher({ navigation: true }) dans ce cas.
 */
export function reafficher() {
  etat.reaffichage++
}

/**
 * Fait lire une phrase par les lecteurs d'écran (zone aria-live de la coque).
 * Même technique que la démo : on vide d'abord la zone, puis on écrit la
 * phrase un peu après, pour qu'une phrase identique soit relue.
 */
export function annoncer(message) {
  etat.annonce = ''
  setTimeout(() => {
    etat.annonce = message
  }, 30)
}

// Mode démo : la « base de données » de la démo, modifiée par les actions
// (décider, valider...). Comme dans la démo des CMO, l'écran affiche toujours
// une copie (etat.donnees), jamais cet objet lui-même.
let demoData = null

/** Renvoie les données de démo modifiables (utilisé par actions.js). */
export function donneesDemo() {
  return demoData
}

/** Après une action en mode démo : l'écran reçoit une copie à jour des données. */
export function publierDemo() {
  etat.donnees = cloner(demoData)
  etat.majA = new Date()
}

/**
 * Recalcule le montant « à gagner » de la semaine après une décision en mode
 * démo : la somme de ce qui reste à gagner sur les alertes encore ouvertes.
 * Repris de demoRecalculerSemaine() de la démo.
 */
export function demoRecalculerSemaine() {
  if (!demoData) return
  const aGagner = (demoData.a_decider || []).reduce((total, a) => total + (Number(a.a_gagner) || 0), 0)
  demoData.semaine = demoData.semaine || { hausse_mensuelle: 0, a_gagner: 0, produits: [] }
  demoData.semaine.a_gagner = aGagner
}

// Chargement en cours (promesse), et rechargement demandé pendant ce temps
let chargementEnCours = null
let rechargementSuivant = null

// Tant qu'un document est en lecture, on recharge toutes les 5 secondes.
// Choix : le boulanger n'attend pas la lecture (il scanne le suivant, ou
// revient à Aujourd'hui) ; le document apparaît tout seul dans « À valider »
// dès qu'il est lu, sans bouton « Actualiser ». On s'arrête dès qu'il n'y a
// plus de lecture en cours, pour ne pas solliciter le serveur pour rien.
const RELECTURE_MS = 5000
let minuteurLectures = null

/**
 * Charge les données à afficher : celles de la démo, ou celles du serveur.
 * Renvoie une promesse, qui ne lève jamais d'erreur : en cas d'échec,
 * etat.erreur contient une phrase pour le boulanger (bandeau « Connexion
 * impossible » avec « Réessayer »), et les dernières données restent affichées.
 * Choix : si un chargement est déjà en cours, on ne le double pas, mais on en
 * relance UN après lui. Ainsi, après une validation, l'écran reçoit bien les
 * données d'après la validation, même si un autre chargement tournait.
 */
export function charger() {
  if (MODE_DEMO) {
    if (!demoData) demoData = cloner(DONNEES_DEMO)
    publierDemo()
    etat.erreur = null
    etat.acces = false
    return Promise.resolve()
  }
  if (chargementEnCours) {
    rechargementSuivant = rechargementSuivant || chargementEnCours.then(() => {
      rechargementSuivant = null
      return charger()
    })
    return rechargementSuivant
  }
  etat.chargement = true
  chargementEnCours = lireDonneesServeur()
    .then((donnees) => {
      etat.donnees = donnees
      etat.majA = new Date()
      etat.erreur = null
      clearTimeout(minuteurLectures)
      minuteurLectures = donnees.en_lecture ? setTimeout(charger, RELECTURE_MS) : null
    })
    .catch((erreur) => {
      etat.erreur = erreur.message
    })
    .finally(() => {
      etat.chargement = false
      chargementEnCours = null
    })
  return chargementEnCours
}

/**
 * Les aperçus de documents sont des adresses temporaires créées par le
 * navigateur (URL.createObjectURL) : on les libère pour rendre la mémoire,
 * en quittant Valider ou en réinitialisant la démo. Repris de libererApercus().
 */
export function libererApercus() {
  Object.values(etat.apercus).forEach((a) => {
    if (a && a.url) URL.revokeObjectURL(a.url)
  })
  etat.apercus = {}
}

/**
 * Remet le Scanner au départ : on libère l'aperçu de la photo et on arrête
 * le suivi de lecture en cours. Repris de recommencerScan() de la démo.
 */
export function recommencerScan() {
  const s = etat.scan
  if (s.apercu) URL.revokeObjectURL(s.apercu)
  if (s.suivi) clearTimeout(s.suivi.minuteur)
  etat.scan = scanDeDepart()
}

/**
 * Bouton « Réinitialiser » du bandeau de démo : on repart des données
 * d'origine et on efface tout ce que l'utilisateur a fait (décisions,
 * corrections, envois).
 */
export function demoReinitialiser() {
  demoData = cloner(DONNEES_DEMO)
  etat.donnees = cloner(demoData)
  etat.validations = {}
  etat.corrections = {}
  etat.dates = {}
  etat.resultats = {}
  libererApercus()
  recommencerScan()
  etat.majA = new Date()
  annoncer('Mode démo réinitialisé.')
}
