/*
  Actions du boulanger qui partent vers le serveur (ticket #21).

  Reprend la partie « Actions serveur » de la démo des CMO (mini-app/index.html,
  lignes 3323 à 3463). Deux versions pour chaque action :
    - mode démo : elle modifie les données de démo, après un petit délai
      (220 ms) qui imite le temps de réponse d'un serveur, comme dans la démo ;
    - mode réel (branchement des écrans) : elle appelle notre API FastAPI
      (#19 documents, #31 décisions), puis recharge les données.

  Choix : regrouper les actions dans un seul fichier, pour que les écrans ne
  sachent pas s'ils parlent à la démo ou au vrai serveur.
*/

import { ErreurApi, appelerApi } from './api.js'
import { MODE_DEMO, annoncer, charger, cloner, demoRecalculerSemaine, donneesDemo, etat, publierDemo, reafficher, recommencerScan } from './etat.js'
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
  // Mode réel. « vu » sur un message : en mode réel, les seuls messages sont
  // les lectures impossibles (voir lireDonneesServeur) ; « OK, compris » les
  // refuse, pour qu'elles quittent la liste. Rien n'entre dans les prix.
  const corps = reponse === 'vu' ? { reponse: 'refuser' } : { reponse, ...(extra || {}) }
  return appelerApi('/documents/' + id + '/validation', { methode: 'POST', json: corps }).then((r) => {
    fichiersEnvoyes.delete(String(id)) // validé ou refusé : la photo n'est plus utile (relecture d'Audrey, #74)
    return r
  })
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
  // Mode réel : la décision est enregistrée par le serveur (#31), puis l'écran
  // affiche « C'est noté » comme en démo, et les listes sont rechargées.
  return appelerApi('/decisions', { methode: 'POST', json: { alerte_id: alerte.id, choix, changer: !!changer } }).then(() => {
    etat.resultats[alerte.id] = { choix, alerte: cloner(alerte) }
    etat.copie = false
    reafficher()
    annoncer('Décision enregistrée : ' + choix)
    charger()
    return { ok: true }
  })
}

/**
 * « Annuler » juste après une décision (test du 18/12) : la décision est
 * effacée, et l'alerte revient dans « À décider », sans passer par
 * « Changer d'avis ». Renvoie une promesse, rejetée en cas d'échec.
 */
export function annulerDecision(alerte) {
  const fini = () => {
    delete etat.resultats[alerte.id]
    reafficher()
    annoncer('Décision annulée.')
  }
  if (MODE_DEMO) {
    return new Promise((resolve) => {
      setTimeout(() => {
        const demo = donneesDemo()
        demo.decisions = (demo.decisions || []).filter((x) => String(x.alerte_id) !== String(alerte.id))
        if (!(demo.a_decider || []).some((x) => String(x.id) === String(alerte.id))) {
          demo.a_decider = [...(demo.a_decider || []), cloner(alerte)].sort((a, b) => b.a_gagner - a.a_gagner)
        }
        demoRecalculerSemaine()
        publierDemo()
        fini()
        resolve({ ok: true })
      }, DELAI_DEMO)
    })
  }
  return appelerApi('/decisions/' + alerte.id + '/annulation', { methode: 'POST' }).then(() => {
    fini()
    charger()
    return { ok: true }
  })
}

/**
 * Note que le boulanger a envoyé ou copié son message de négociation
 * (test du 18/12) : au retour sur l'écran, il voit « Message copié ou envoyé le... »
 * au lieu d'un bouton qui l'invite à l'envoyer de nouveau. Mercuriale
 * n'envoie rien : seule la date est gardée. Une erreur n'empêche pas l'envoi
 * (déjà fait par le téléphone) : elle est seulement écrite dans la console.
 */
export function noterMessageEnvoye(alerteId) {
  const le = new Date().toISOString()
  if (etat.resultats[alerteId]) etat.resultats[alerteId].message_envoye_le = le
  if (MODE_DEMO) {
    const decision = (donneesDemo().decisions || []).find((x) => String(x.alerte_id) === String(alerteId))
    if (decision) decision.message_envoye_le = le
    publierDemo()
    return Promise.resolve()
  }
  return appelerApi('/decisions/' + alerteId + '/message-envoye', { methode: 'POST' })
    .then(() => charger())
    .catch((e) => console.warn('[Mercuriale] envoi du message non noté :', e.message))
}

/**
 * Le boulanger corrige la date imprimée (remarque de Jane, PR #68) : en mode
 * réel, elle est enregistrée tout de suite, et l'ordre de validation
 * (« Validez d'abord... ») est recalculé au rechargement. Sans relecture.
 * Une erreur n'empêche rien : la date part aussi avec la validation.
 */
export function enregistrerDate(id, date) {
  etat.dates[id] = date
  if (MODE_DEMO || !date) return Promise.resolve()
  return appelerApi('/documents/' + id + '/date', { methode: 'POST', json: { date_document: date } })
    .then(() => charger())
    .catch((e) => console.warn('[Mercuriale] date non enregistrée, elle partira avec la validation :', e.message))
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
      // Mode réel : les listes et les alertes changent (nouvelle hausse...)
      if (!MODE_DEMO) charger()
    })
    .catch((e) => {
      // 409 : déjà validé ou refusé (autre onglet, double clic...). Ce n'est
      // pas une panne : l'écran le dit, et rien n'a été fait deux fois.
      // 423 : un document plus ancien du même fournisseur attend (autre onglet...).
      // L'écran affiche la phrase du serveur, qui dit lequel valider d'abord.
      if (e instanceof ErreurApi && e.statut === 423) {
        delete etat.validations[id]
        charger()
        throw e
      }
      if (e instanceof ErreurApi && e.statut === 409) {
        etat.validations[id] = { statut: 'refusee', deja: true, expiree: false, reprendre: false }
        reafficher()
        charger()
        return
      }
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
 * clic, l'aperçu est préparé (statut « charge » en démo, puis « ok »).
 * Repris de basculerApercu() de la démo.
 */
export function basculerApercu(id) {
  const a = etat.apercus[id]
  if (a) {
    a.ouvert = !a.ouvert
    return
  }
  if (MODE_DEMO) {
    etat.apercus[id] = { statut: 'charge', ouvert: true }
    const v = etat.donnees && (etat.donnees.a_valider || []).find((x) => String(x.id) === String(id))
    setTimeout(() => {
      etat.apercus[id] = { statut: 'ok', ouvert: true, url: demoCreerApercuUrl(v), pdf: false }
    }, 200)
    return
  }
  // Mode réel : le serveur ne garde pas la photo (choix RGPD du #19). Elle est
  // montrée seulement si elle a été envoyée depuis ce navigateur (#73) ; sinon
  // le bouton n'est pas affiché (apercuDisponible).
  const fichier = fichiersEnvoyes.get(String(id))
  if (!fichier) return
  etat.apercus[id] = { statut: 'ok', ouvert: true, url: URL.createObjectURL(fichier), pdf: fichier.type === 'application/pdf' }
}

// ---------- Scanner : choix et envoi des documents ----------

// Taille maximale d'un PDF : la démo des CMO avait 10 Mo (limite de n8n).
// Nous gardons 10 Mo, une limite raisonnable aussi pour notre API.
const TAILLE_MAX = 10 * 1024 * 1024

/** Vrai si le fichier est une photo ou un PDF assez léger. */
function fichierAccepte(f) {
  return /^image\//.test(f.type) || (f.type === 'application/pdf' && f.size <= TAILLE_MAX)
}

/**
 * Un seul fichier choisi (photo prise ou fichier importé) : on prépare
 * l'aperçu, le boulanger vérifie que c'est lisible avant d'envoyer.
 * Repris de choisirFichier() de la démo. Le type n'est plus deviné d'après
 * le nom du fichier : il vient du choix Facture / Devis en haut du Scanner.
 */
export function choisirFichier(fichier, origine) {
  if (!fichier) return
  const s = etat.scan
  if (!/^image\//.test(fichier.type) && fichier.type !== 'application/pdf') {
    s.erreur = "Ce format n'est pas pris en charge. Envoyez une photo ou un PDF."
    return
  }
  if (fichier.type === 'application/pdf' && fichier.size > TAILLE_MAX) {
    s.erreur = 'Ce PDF dépasse 10 Mo. Envoyez seulement les pages utiles (ou une photo).'
    return
  }
  if (s.apercu) URL.revokeObjectURL(s.apercu)
  s.fichier = fichier
  s.origine = origine === 'photo' ? 'photo' : 'import'
  s.apercu = /^image\//.test(fichier.type) ? URL.createObjectURL(fichier) : null
  s.erreur = null
  s.statut = 'pret'
}

/**
 * Plusieurs fichiers choisis ou déposés : envoi groupé, un par un, dans
 * l'ordre des noms (« facture 2 » avant « facture 10 »).
 * Repris de choisirFichiers() de la démo.
 */
export function choisirFichiers(liste) {
  const tous = Array.from(liste || [])
  const fichiers = tous.filter(fichierAccepte)
  const s = etat.scan
  if (!fichiers.length) {
    s.erreur = 'Format non pris en charge ou PDF de plus de 10 Mo. Envoyez des photos ou des PDF plus légers.'
    return
  }
  if (fichiers.length === 1) {
    choisirFichier(fichiers[0])
    return
  }
  const ecartes = tous.length - fichiers.length
  fichiers.sort((a, b) => a.name.localeCompare(b.name, 'fr', { numeric: true }))
  s.lot = fichiers.map((f) => ({ fichier: f, type: s.type, statut: 'attente', message: null }))
  s.statut = 'lot'
  s.erreur = ecartes ? ecartes + ' fichier' + (ecartes > 1 ? 's' : '') + ' écarté' + (ecartes > 1 ? 's' : '') + ' (format non pris en charge ou PDF de plus de 10 Mo).' : null
  s.lotEnCours = false
  s.lotFini = false
}

/**
 * Mode démo : ce que « l'IA » pense du document : « facture », « devis », ou
 * null si elle n'est pas sûre. On le devine au nom du fichier
 * (« devis_bocage.pdf ») ; un nom qui dit les deux donne null, un nom qui ne
 * dit rien donne le type choisi. La vraie réponse viendra de l'agent de
 * lecture (ticket #18), qui regarde le contenu du document.
 */
function demoTypeLu(nom, type) {
  const nomBas = String(nom || '').toLowerCase()
  const devis = /devis|tarif|catalogue|mercuriale/.test(nomBas)
  const facture = /factur/.test(nomBas)
  if (devis && facture) return null
  if (devis) return 'devis'
  if (facture) return 'facture'
  return type
}

/**
 * Mode démo : ajoute un document lu à « À valider », avec deux lignes
 * fictives. Repris de demoAjouterDocument() de la démo. Renvoie le document.
 */
function demoAjouterDocument(nomFichier, type) {
  const demo = donneesDemo()
  if (!demo) return null
  const nouvId = Math.floor(Date.now() % 100000)
  const doc = {
    id: nouvId, source: 'app', qualite_image: 'nette', avertissement: null, informations: null, attendre: null,
    fournisseur: 'Fournisseur démo',
    type_document: type,
    numero_document: 'DEMO-' + String(nouvId).slice(-3),
    date_document: new Date().toISOString().slice(0, 10),
    nb_lignes: 2, nb_doutes: 0, nom_fichier: nomFichier,
    lignes: [
      { produit: 'Beurre de tourage 82 %', libelle_exact: 'PLAQ BEUR 82% 2KG', quantite: 5, prix_unitaire_ht: 17.4, montant_ht: 87, prix_par_unite_base: 8.7, unite_base: 'kg', doute: false, motif_doute: null },
      { produit: 'Farine T65', libelle_exact: 'FARINE T65 SAC 25KG', quantite: 4, prix_unitaire_ht: 20.5, montant_ht: 82, prix_par_unite_base: 0.82, unite_base: 'kg', doute: false, motif_doute: null },
    ],
  }
  demo.a_valider = demo.a_valider || []
  demo.a_valider.push(doc)
  publierDemo()
  return doc
}

// ---------- Mode réel : envoi et suivi de la lecture (#19) ----------

// Toutes les combien on redemande où en est la lecture. Choix : 3 secondes,
// assez pour voir le résultat vite (une lecture prend de 10 s à 2 min), sans
// charger le serveur : environ 20 demandes par minute et par document.
const SUIVI_MS = 3000

// Message d'Aïssatou (relecture de la PR #57) quand le serveur ne répond pas
// pendant le suivi : on le dit, et on continue à demander.
const MESSAGE_RESEAU = 'Le serveur ne répond pas. Nouvel essai en cours…'

/**
 * Les fichiers envoyés depuis ce navigateur, par identifiant de document (#73).
 * Le serveur ne garde pas les photos (RGPD, #19) : seule la personne qui vient
 * d'envoyer le document peut le revoir, tant que la page n'est pas rechargée.
 * Choix : on garde le fichier lui-même (pas une adresse) ; chaque ouverture crée
 * une adresse, que libererApercus() (etat.js) libère en quittant Valider.
 * Relecture d'Audrey (#74) : pour ne pas remplir la mémoire du téléphone, un
 * fichier est oublié dès que son document est validé ou refusé (repondre), et
 * on n'en garde jamais plus de FICHIERS_MAX (les plus anciens partent).
 */
const fichiersEnvoyes = new Map()
const FICHIERS_MAX = 20

/** Vrai si la photo ou le PDF du document peut être montré sur cet appareil (#73). */
export function apercuDisponible(id) {
  return MODE_DEMO || fichiersEnvoyes.has(String(id))
}

/** Envoie un fichier par la route de son tunnel (facture ou devis). Renvoie { id, etat }. */
function envoyerFichier(fichier, type) {
  const nom = encodeURIComponent(fichier.name || 'document')
  return appelerApi('/documents/' + type + '?nom_fichier=' + nom, { methode: 'POST', fichier }).then((envoi) => {
    fichiersEnvoyes.set(String(envoi.id), fichier)
    // Une Map garde l'ordre d'arrivée : la première clé est la plus ancienne
    if (fichiersEnvoyes.size > FICHIERS_MAX) fichiersEnvoyes.delete(fichiersEnvoyes.keys().next().value)
    return envoi
  })
}

/**
 * Attend la fin de la lecture d'un document, en redemandant son état toutes
 * les 3 secondes. Renvoie une promesse, résolue avec la fiche du document
 * quand il n'est plus « lecture » (a_valider, type_a_confirmer, doublon, erreur).
 *   - surReseau(message) : appelé avec MESSAGE_RESEAU quand le serveur ne
 *     répond pas, puis avec '' quand il répond de nouveau ;
 *   - actif() : faux si le boulanger est passé à autre chose (on arrête) ;
 *   - garderMinuteur(m) : range le minuteur, pour pouvoir l'arrêter.
 * Choix : un document inconnu (404) arrête le suivi avec une erreur, car
 * redemander ne changerait rien.
 */
function attendreLecture(id, { surReseau = () => {}, actif = () => true, garderMinuteur = () => {} } = {}) {
  return new Promise((resolve) => {
    const demander = () => {
      if (!actif()) return
      appelerApi('/documents/' + id)
        .then((fiche) => {
          surReseau('')
          if (fiche.etat === 'lecture') garderMinuteur(setTimeout(demander, SUIVI_MS))
          else resolve(fiche)
        })
        .catch((erreur) => {
          if (erreur instanceof ErreurApi && erreur.statut === 404) {
            resolve({ id, etat: 'erreur', message: erreur.message })
            return
          }
          surReseau(MESSAGE_RESEAU)
          garderMinuteur(setTimeout(demander, SUIVI_MS))
        })
    }
    garderMinuteur(setTimeout(demander, SUIVI_MS))
  })
}

/**
 * Traduit la fiche d'un document lu en résultat pour le Scanner (même forme
 * qu'en démo) : valider, type-a-confirmer, et deux cas en plus du mode réel,
 * doublon et erreur, que BlocEnvoye.vue affiche avec le message du serveur.
 */
function resultatLecture(fiche) {
  if (fiche.etat === 'a_valider') return { genre: 'valider', id: fiche.id, doc: fiche }
  if (fiche.etat === 'type_a_confirmer') return { genre: 'type-a-confirmer', typeLu: fiche.type_lu || null, id: fiche.id }
  if (fiche.etat === 'doublon') return { genre: 'doublon', message: fiche.message }
  return { genre: 'erreur', message: fiche.message || 'Lecture impossible. Renvoyez le document.' }
}

/** Mode réel de « Envoyer à Mercuriale » : envoi, puis suivi jusqu'au résultat. */
function envoyerDocumentServeur(s) {
  envoyerFichier(s.fichier, s.type)
    .then((envoi) => {
      s.statut = 'envoye'
      s.suivi = { resultat: null, anime: false, minuteur: null, id: envoi.id, reseau: '' }
      reafficher()
      annoncer('Document envoyé.')
      const suivi = s.suivi
      return attendreLecture(envoi.id, {
        surReseau: (message) => { suivi.reseau = message },
        actif: () => etat.scan.suivi === suivi, // le boulanger n'a pas recommencé
        garderMinuteur: (m) => { suivi.minuteur = m },
      }).then(async (fiche) => {
        if (etat.scan.suivi !== suivi) return
        // « C'est lu » cherche le document dans À valider : on recharge d'abord
        if (fiche.etat === 'a_valider') await charger()
        suivi.resultat = resultatLecture(fiche)
        suivi.anime = true
        annoncer({ valider: 'Lecture terminée. À vous de valider.', 'type-a-confirmer': 'Facture ou devis ? À vous de confirmer.' }[suivi.resultat.genre] || fiche.message || 'Lecture terminée.')
      })
    })
    .catch((erreur) => {
      // L'envoi lui-même a échoué (fichier refusé, serveur injoignable) : on
      // revient à l'aperçu, avec le message, pour pouvoir réessayer
      s.statut = 'pret'
      s.erreur = erreur.message
    })
}

/**
 * « Envoyer à Mercuriale » : envoie le document choisi, puis suit sa lecture.
 * En mode démo, l'envoi prend 450 ms et la lecture 1,5 s (valeurs de la
 * démo). Le résultat est rangé dans s.suivi.resultat :
 *   - { genre: 'valider', id, doc } : lu, à valider ;
 *   - { genre: 'type-a-confirmer', typeLu } : l'IA a lu un autre type que celui
 *     choisi, ou n'est pas sûre (typeLu null) : on demande au boulanger (#49).
 * La démo des CMO interrogeait n8n toutes les quelques secondes pour trouver
 * le résultat ; notre API pourra le renvoyer directement (ticket #19).
 */
export function envoyerDocument() {
  const s = etat.scan
  if (!s.fichier || s.statut === 'envoi') return
  s.statut = 'envoi'
  s.erreur = null
  annoncer('Envoi en cours…')
  if (!MODE_DEMO) {
    envoyerDocumentServeur(s)
    return
  }
  const nom = s.fichier.name || 'document'
  const type = s.type
  setTimeout(() => {
    s.statut = 'envoye'
    s.suivi = { resultat: null, anime: false, minuteur: null }
    reafficher()
    annoncer('Document envoyé.')
    // La lecture : si le type lu n'est pas celui choisi, on demande au boulanger ; sinon « à valider »
    const suivi = s.suivi
    suivi.minuteur = setTimeout(() => {
      const typeLu = demoTypeLu(nom, type)
      if (typeLu !== type) {
        suivi.resultat = { genre: 'type-a-confirmer', typeLu }
        annoncer('Facture ou devis ? À vous de confirmer.')
      } else {
        const doc = demoAjouterDocument(nom, type)
        suivi.resultat = { genre: 'valider', id: doc.id, doc }
        annoncer('Lecture terminée. À vous de valider.')
      }
      suivi.anime = true
    }, 1500)
  }, 450)
}

/**
 * Le boulanger dit si le document est une facture ou un devis (ticket #49).
 * Le document est déjà lu : on garde la lecture, sans rien renvoyer à l'IA,
 * et il passe « à valider » avec le bon type. Le boulanger a le dernier mot,
 * même s'il contredit l'IA.
 */
export function confirmerType(type) {
  const s = etat.scan
  if (!s.suivi || !s.fichier) return
  if (!MODE_DEMO) {
    // Mode réel : le serveur refait les calculs avec ce type, sans relire (#19)
    const suivi = s.suivi
    appelerApi('/documents/' + suivi.id + '/type', { methode: 'POST', json: { type_document: type } })
      .then(async (fiche) => {
        s.type = type
        await charger()
        suivi.resultat = { genre: 'valider', id: fiche.id, doc: fiche }
        suivi.anime = true
        annoncer('Type confirmé : ' + type + '. À vous de valider.')
      })
      .catch((erreur) => {
        suivi.reseau = erreur.message
      })
    return
  }
  s.type = type
  const doc = demoAjouterDocument(s.fichier.name || 'document', type)
  s.suivi.resultat = { genre: 'valider', id: doc.id, doc }
  s.suivi.anime = true
  annoncer('Type confirmé : ' + type + '. À vous de valider.')
}

/** Même chose pour un document d'un envoi groupé. */
export function confirmerTypeLot(item, type) {
  if (!MODE_DEMO) {
    appelerApi('/documents/' + item.id + '/type', { methode: 'POST', json: { type_document: type } })
      .then(() => {
        item.type = type
        item.statut = 'ok'
        item.message = null
        annoncer('Type confirmé : ' + type + '.')
        charger()
      })
      .catch((erreur) => {
        item.message = erreur.message
      })
    return
  }
  item.type = type
  demoAjouterDocument(item.fichier.name, type)
  item.statut = 'ok'
  item.message = null
  annoncer('Type confirmé : ' + type + '.')
}

/**
 * Envoi groupé : les documents partent un par un, dans l'ordre. Un document
 * déjà envoyé n'est pas renvoyé (utile pour « Renvoyer les échecs »).
 * Repris de envoyerLot() de la démo.
 */
export function envoyerLot() {
  const s = etat.scan
  s.lotEnCours = true
  s.lotFini = false
  let i = 0
  const suivant = () => {
    const item = s.lot && s.lot[i]
    if (!item) {
      s.lotEnCours = false
      s.lotFini = true
      annoncer('Envoi groupé terminé.')
      if (!MODE_DEMO) charger() // les documents lus arrivent dans « À valider »
      return
    }
    if (item.statut === 'ok') {
      i++
      suivant()
      return
    }
    item.statut = 'envoi'
    if (!MODE_DEMO) {
      // Mode réel : envoi, puis attente de la lecture avant le document suivant.
      // Choix : un par un, comme en démo. Plus lent qu'en parallèle, mais le
      // boulanger voit chaque résultat dans l'ordre, et le quota gratuit de
      // l'IA n'est pas épuisé d'un coup.
      envoyerFichier(item.fichier, item.type)
        .then((envoi) => {
          item.id = envoi.id
          return attendreLecture(envoi.id, { actif: () => etat.scan.lot === s.lot })
        })
        .then((fiche) => {
          const r = resultatLecture(fiche)
          if (r.genre === 'valider') {
            item.statut = 'ok'
            item.message = null
          } else if (r.genre === 'type-a-confirmer') {
            item.statut = 'type'
            item.message = r.typeLu ? 'Ressemble à ' + (r.typeLu === 'devis' ? 'un devis' : 'une facture') + '. Confirmez :' : 'Facture ou devis ? Confirmez :'
          } else {
            item.statut = 'erreur'
            item.message = r.message
          }
        })
        .catch((erreur) => {
          item.statut = 'erreur'
          item.message = erreur.message
        })
        .finally(() => {
          i++
          suivant()
        })
      return
    }
    setTimeout(() => {
      const typeLu = demoTypeLu(item.fichier.name, item.type)
      if (typeLu !== item.type) {
        // Pas un échec : la pastille attend que le boulanger confirme le type
        item.statut = 'type'
        item.message = typeLu ? 'Ressemble à ' + (typeLu === 'devis' ? 'un devis' : 'une facture') + '. Confirmez :' : 'Facture ou devis ? Confirmez :'
      } else {
        demoAjouterDocument(item.fichier.name, item.type)
        item.statut = 'ok'
        item.message = null
      }
      i++
      setTimeout(suivant, 350)
    }, 350)
  }
  suivant()
}

/** « Scanner un autre document » : retour au départ du Scanner, en gardant le type choisi. */
export function autreDocument() {
  const type = etat.scan.type
  recommencerScan()
  etat.scan.type = type
}
