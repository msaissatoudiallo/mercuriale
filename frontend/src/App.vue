<!--
  Coque de l'application Mercuriale (ticket #21) : tout ce qui reste à l'écran
  quand on change de page.

  Reprend à l'identique la coque de la démo des CMO (mini-app/index.html,
  HTML lignes 2377 à 2458, comportement lignes 5260 à 5645) :
    - le bandeau « Mode démo · données fictives » ;
    - sur ordinateur (900 px et plus), la barre latérale : marque, bouton
      Scanner, rubriques, zone de dépôt des fichiers ;
    - la zone <main id="ecran"> où s'affiche l'écran de la page (RouterView) ;
    - le plateau d'action en bas (Décision, Valider) ;
    - sur téléphone, la barre d'onglets en bas, avec sa pastille qui glisse ;
    - la racine des feuilles du bas et la zone lue par les lecteurs d'écran.
  Mêmes noms de classes que la démo : le CSS (style.css) s'applique tel quel.
-->

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BOULANGERIE, MODE_DEMO, annoncer, charger, demoReinitialiser, etat, libererApercus } from './etat.js'
import { verifierApi } from './api.js'
import EtatApi from './composants/EtatApi.vue'
import { estSuspect } from './outils/formats.js'

const route = useRoute()
const routeur = useRouter()

// Éléments de la page dont on a besoin pour les animations et les mesures
const ecranEl = ref(null)
const piedEl = ref(null)
const navBarre = ref(null)
const navPastille = ref(null)
const champFichiers = ref(null)

// Vrai si l'utilisateur a demandé moins d'animations dans son système
const REDUIT = window.matchMedia('(prefers-reduced-motion: reduce)')

// Les données arrivent avant le premier affichage (en mode démo, tout de suite)
charger()

// Ticket #8 : on vérifie que le serveur répond, sans attendre la réponse pour
// afficher les écrans (le résultat apparaît dans le bandeau du haut).
verifierApi()

// ---------- Onglet actif ----------

// Nom de l'écran affiché (voir meta.nom dans routeur.js)
const nomEcran = computed(() => route.meta.nom || 'aujourdhui')

/**
 * Vrai si l'onglet donné correspond à l'écran affiché. Comme dans la démo,
 * « Aujourd'hui » reste actif sur Décision et Valider, qu'on ouvre depuis lui.
 */
function estActif(onglet) {
  return onglet === nomEcran.value || (onglet === 'aujourdhui' && ['decision', 'valider'].includes(nomEcran.value))
}

/** Valeur de aria-current : « page » sur l'onglet actif, rien sinon. */
function courant(onglet) {
  return estActif(onglet) ? 'page' : null
}

// ---------- Pastille du nombre de choses à traiter ----------

// Documents à valider + alertes à décider : le chiffre affiché sur « Aujourd'hui »
const aTraiter = computed(() => {
  const d = etat.donnees
  return (d && d.a_valider ? d.a_valider.length : 0) + (d && d.a_decider ? d.a_decider.length : 0)
})

// Vrai si un document à valider est suspect : la pastille passe en rouge
const suspect = computed(() => {
  const d = etat.donnees
  return d && d.a_valider ? d.a_valider.some(estSuspect) : false
})

// Ce que lit un lecteur d'écran sur le lien « Aujourd'hui » quand il y a quelque chose à traiter
const etiquetteAujourdhui = computed(() =>
  aTraiter.value > 0
    ? "Aujourd'hui, " + aTraiter.value + ' à traiter' + (suspect.value ? ', dont un document suspect' : '')
    : null,
)

// ---------- Barre d'onglets ou plateau d'action ----------

// Pas de barre d'onglets sur les écrans « profonds » (Décision, Valider) ni sur l'écran d'accès
const sansNav = computed(() => etat.acces || !!route.meta.sansNav)

// Classes de la zone d'écran : marge du bas selon ce qu'il y a dessous
const classesEcran = computed(() => ({
  'avec-pied': !!etat.pied && !etat.pied.court,
  'avec-pied-court': !!etat.pied && etat.pied.court,
  'sans-nav': !etat.pied && sansNav.value,
}))

/**
 * Le plateau d'action est fixé en bas : on réserve sous l'écran la place
 * qu'il occupe vraiment (sa hauteur change avec les polices ou la taille du
 * texte). Repris de ajusterPied() de la démo.
 */
function ajusterPied() {
  const pied = piedEl.value
  const ecran = ecranEl.value
  if (!pied || !ecran) return
  if (!etat.pied) {
    ecran.style.paddingBottom = ''
    return
  }
  const basPied = Math.round(pied.offsetHeight + (parseFloat(getComputedStyle(pied).bottom) || 0))
  ecran.style.paddingBottom = basPied + 16 + 'px'
  ecran.style.setProperty('--pied-bas', basPied + 'px')
}

/**
 * Un élément qui reçoit le focus au clavier ne doit pas rester caché sous les
 * barres fixes du haut et du bas. Repris de margesDefilement() de la démo.
 */
function margesDefilement() {
  const pied = piedEl.value
  let bas = 0
  if (etat.pied && pied) bas = Math.round(pied.offsetHeight + (parseFloat(getComputedStyle(pied).bottom) || 0))
  else if (!sansNav.value) bas = document.getElementById('nav-zone')?.offsetHeight || 0
  const barre = ecranEl.value?.querySelector('.barre-haut')
  const bandeau = document.getElementById('bandeau-demo')
  const haut = (barre ? barre.offsetHeight : 0) + (bandeau && !bandeau.hidden ? bandeau.offsetHeight : 0)
  const racine = document.documentElement
  racine.style.scrollPaddingBottom = bas ? bas + 16 + 'px' : ''
  racine.style.scrollPaddingTop = haut ? haut + 12 + 'px' : ''
}

// ---------- Pastille qui glisse sous l'onglet actif (téléphone) ----------

/**
 * Place la pastille blanche sous l'onglet actif. Sans animation au premier
 * affichage ou après un redimensionnement. Repris de placerPastille() de la démo.
 */
function placerPastille(sansAnim) {
  const barre = navBarre.value
  const pastille = navPastille.value
  if (!barre || !pastille || sansNav.value) return
  const actif = barre.querySelector('[aria-current="page"]')
  if (!actif) {
    pastille.style.opacity = '0'
    return
  }
  if (sansAnim) pastille.style.transition = 'none'
  pastille.style.width = actif.offsetWidth + 'px'
  pastille.style.transform = 'translate3d(' + actif.offsetLeft + 'px, 0, 0)'
  pastille.style.opacity = '1'
  barre.classList.add('a-pastille')
  if (sansAnim) {
    void pastille.offsetWidth // force le navigateur à appliquer la position avant de remettre la transition
    pastille.style.transition = ''
  }
}

// ---------- Animation d'entrée d'un écran ----------

// Adresse précédente, pour savoir dans quel sens on navigue
let routePrecedente = null
// Vrai une fois la toute première entrée jouée (la version complète, « premiere »)
let entreeFaite = false
// Vrai une fois le premier écran affiché (on ne vole pas le focus au chargement)
let premierRenduFait = false
// Vrai si la pastille était cachée au rendu précédent (on la replace sans animation)
let navCachee = true

/**
 * Profondeur d'une adresse : 0 pour un onglet, 1 pour Décision ou Valider,
 * 2 pour « Changer d'avis ». Sert à choisir le sens du glissement.
 */
function profondeur(chemin) {
  if (/^\/decision\/\d+\/changer/.test(chemin)) return 2
  if (/^\/(decision|valider)\//.test(chemin)) return 1
  return 0
}

/**
 * Sens de l'animation : « avant » si on descend (Aujourd'hui vers Décision),
 * « arriere » si on remonte, « onglet » entre deux onglets. Même règle que la démo.
 */
function sensNavigation(avant, apres) {
  const pa = profondeur(avant)
  const pb = profondeur(apres)
  return pb > pa ? 'avant' : pb < pa ? 'arriere' : 'onglet'
}

/**
 * Rejoue l'animation d'entrée de l'écran : on retire la classe, on force le
 * navigateur à le remarquer, puis on la remet. La première fois, la version
 * complète (« premiere »). Repris de afficher() de la démo.
 */
function jouerEntree(sens) {
  const ecran = ecranEl.value
  if (!ecran) return
  ecran.classList.remove('entree-ecran', 'premiere')
  ecran.setAttribute('data-sens', sens)
  void ecran.offsetWidth
  ecran.classList.add('entree-ecran')
  if (!entreeFaite && etat.donnees) {
    ecran.classList.add('premiere')
    entreeFaite = true
  }
}

/**
 * Au changement d'écran, le plateau d'action arrive par le bas (sauf si
 * l'utilisateur veut moins d'animations). Repris de la démo.
 */
function animerPied(sens) {
  const pied = piedEl.value
  if (!etat.pied || !pied || sens === 'vue' || REDUIT.matches || !pied.animate) return
  pied.animate(
    [{ opacity: 0, transform: 'translate3d(0, 24px, 0)' }, { opacity: 1, transform: 'none' }],
    { duration: 360, delay: 60, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'backwards' },
  )
}

/** Titre de l'onglet du navigateur, selon l'écran (mêmes titres que la démo). */
function titreDocument() {
  const nom = nomEcran.value
  if (nom === 'prix') return 'Mes prix · Mercuriale'
  if (nom === 'historique') return 'Historique · Mercuriale'
  if (nom === 'decision') return route.meta.changer && !etat.resultats[route.params.id] ? "Changer d'avis · Mercuriale" : 'Décision · Mercuriale'
  if (nom === 'valider') return 'À valider · Mercuriale'
  if (nom === 'scanner') return 'Scanner · Mercuriale'
  return 'Mercuriale'
}

/**
 * Tout ce qui suit un changement d'écran, une fois le nouvel écran dessiné :
 * animation, place du plateau, pastille, focus sur le titre, titre de l'onglet.
 */
async function apresNavigation() {
  const chemin = route.path
  const sens = routePrecedente === null ? 'onglet' : sensNavigation(routePrecedente, chemin)
  oublierResultats(routePrecedente, chemin)
  // Hors de Valider, les aperçus de documents ne servent plus : on rend la mémoire
  if (!chemin.startsWith('/valider/')) libererApercus()
  routePrecedente = chemin
  // Hors de l'étape « Changer d'avis », on oublie d'où l'on venait
  if (!route.meta.changer) etat.venuDeDecision = null
  // Nouvel écran : on ferme la feuille du bas et on oublie « message copié », comme la démo
  etat.sheet = null
  etat.copie = false
  await nextTick()
  jouerEntree(sens)
  ajusterPied()
  animerPied(sens)
  margesDefilement()
  placerPastille(navCachee || !premierRenduFait || REDUIT.matches)
  navCachee = sansNav.value
  // Le titre de l'écran prend le focus, pour qu'un lecteur d'écran l'annonce
  // (pas au tout premier affichage, pour ne pas surprendre)
  if (premierRenduFait) {
    const titre = ecranEl.value?.querySelector('h1')
    if (titre) {
      titre.setAttribute('tabindex', '-1')
      titre.focus({ preventScroll: true })
    }
  }
  premierRenduFait = true
  document.title = titreDocument()
  // Le titre est le même avant et après « Changer d'avis » : on le dit aux lecteurs d'écran
  if (route.meta.changer && ecranEl.value?.querySelector('.rappel-changer')) {
    annoncer("Changer d'avis : choisissez à nouveau, ou revenez à votre décision avec le bouton Retour.")
  }
}

/**
 * Une décision qu'on vient de prendre affiche « C'est noté ». Une fois
 * l'écran quitté, et si les données la connaissent, on l'oublie : en y
 * revenant, on voit « Votre décision » et le bouton « Changer d'avis ».
 * Repris du gestionnaire « hashchange » de la démo.
 */
function oublierResultats(avant, apres) {
  const idAvant = (String(avant || '').match(/^\/decision\/(\d+)/) || [])[1]
  const idApres = (apres.match(/^\/decision\/(\d+)/) || [])[1]
  for (const cle of Object.keys(etat.resultats)) {
    // On est resté sur cette décision (par exemple « Changer d'avis ») : on la garde
    if (idAvant === cle && idApres === cle) continue
    const connue = ((etat.donnees && etat.donnees.decisions) || []).some(
      (x) => String(x.alerte_id) === cle && x.alerte && x.choix === etat.resultats[cle].choix,
    )
    if (connue) delete etat.resultats[cle]
  }
}

/**
 * L'écran change sans que l'adresse change (une décision vient d'être prise) :
 * on rejoue l'entrée comme pour un nouvel écran, on remonte en haut et on
 * replace le plateau. La démo appelait afficher({ navigation: true }).
 */
async function apresReaffichage() {
  await nextTick()
  window.scrollTo(0, 0)
  jouerEntree('onglet')
  ajusterPied()
  animerPied('onglet')
  margesDefilement()
}

watch(() => route.fullPath, apresNavigation)
watch(() => etat.reaffichage, apresReaffichage)
// Le plateau apparaît ou disparaît (Décision, Valider) : on réserve sa place
watch(() => etat.pied, () => nextTick(() => { ajusterPied(); margesDefilement() }))

// ---------- Défilement, redimensionnement, clavier, glisser-déposer ----------

/** Ajoute « a-defile » au body dès qu'on a un peu défilé : la barre du haut prend un fond. */
function majDefile() {
  document.body.classList.toggle('a-defile', window.scrollY > 6)
}

/** Fenêtre redimensionnée : on met à jour le mode téléphone et on replace pastille et plateau. */
function auRedimensionnement() {
  etat.mobile = window.innerWidth < 900
  placerPastille(true)
  ajusterPied()
  margesDefilement()
}

/** Échap ferme la feuille du bas, comme dans la démo. */
function auClavier(e) {
  if (e.key === 'Escape' && etat.sheet) etat.sheet = null
}

/**
 * Fichiers déposés ou choisis : on les confie à l'écran Scanner, qui les
 * prépare et les envoie. Choix : passer par l'état partagé pour que la barre
 * latérale et l'écran Scanner restent indépendants.
 */
function deposerFichiers(liste) {
  if (!liste || !liste.length || etat.scan.lotEnCours) return
  etat.fichiersDeposes = Array.from(liste)
  routeur.push('/scanner')
}

/** Un fichier passe au-dessus de la page : on montre la zone de dépôt. */
function auSurvol(e) {
  if (e.dataTransfer && Array.from(e.dataTransfer.types || []).includes('Files')) {
    e.preventDefault()
    document.body.classList.add('depot-actif')
  }
}

/** Le fichier sort de la fenêtre : on cache la zone de dépôt. */
function auDepart(e) {
  if (!e.relatedTarget) document.body.classList.remove('depot-actif')
}

/** Fichier lâché n'importe où sur la page. */
function auDepot(e) {
  if (!e.dataTransfer || !e.dataTransfer.files.length) return
  e.preventDefault()
  document.body.classList.remove('depot-actif')
  deposerFichiers(e.dataTransfer.files)
}

/** Fichiers choisis avec le sélecteur de la barre latérale. */
function auChoixFichiers(e) {
  deposerFichiers(e.target.files)
  e.target.value = '' // pour pouvoir choisir à nouveau le même fichier
}

/** Bouton « Réinitialiser » du bandeau de démo. */
function reinitialiser() {
  demoReinitialiser()
  apresNavigation()
}

// Le plateau peut grandir sans que la fenêtre change (texte agrandi) : on suit sa taille réelle
let observateurPied = null

onMounted(() => {
  if (MODE_DEMO) document.body.classList.add('mode-demo')
  window.addEventListener('scroll', majDefile, { passive: true })
  window.addEventListener('resize', auRedimensionnement)
  window.addEventListener('dragover', auSurvol)
  window.addEventListener('dragleave', auDepart)
  window.addEventListener('drop', auDepot)
  document.addEventListener('keydown', auClavier)
  if (window.ResizeObserver && piedEl.value) {
    observateurPied = new ResizeObserver(() => ajusterPied())
    observateurPied.observe(piedEl.value)
  }
  // Les polices arrivent parfois après le premier affichage : la pastille suit la vraie largeur des onglets
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => placerPastille(true))
  apresNavigation()
})

onBeforeUnmount(() => {
  window.removeEventListener('scroll', majDefile)
  window.removeEventListener('resize', auRedimensionnement)
  window.removeEventListener('dragover', auSurvol)
  window.removeEventListener('dragleave', auDepart)
  window.removeEventListener('drop', auDepot)
  document.removeEventListener('keydown', auClavier)
  if (observateurPied) observateurPied.disconnect()
})
</script>

<template>
  <!-- Bandeau de démonstration : visible seulement en mode démo -->
  <div id="bandeau-demo" class="bandeau-demo" :hidden="!MODE_DEMO">
    <span class="bandeau-demo-point" aria-hidden="true"></span>
    <span>Mode démo · données fictives</span>
    <button type="button" id="btn-demo-reset" @click="reinitialiser">Réinitialiser</button>
    <!-- Ticket #8 : « API OK » ou message d'erreur (rien sans VITE_API_URL) -->
    <EtatApi />
  </div>

  <!-- :inert : pendant une feuille du bas, le reste de la page est inactif (le focus ne peut pas en sortir) -->
  <div class="coque" :inert="!!etat.sheet">
    <!-- Barre latérale : visible sur ordinateur seulement (le CSS la cache sous 900 px) -->
    <aside id="sidebar" class="sidebar" aria-label="Navigation principale">
      <div class="sb-tete">
        <a class="marque" href="#/">
          <span class="logo" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#141418" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21V8.5"/><path d="M12 8.5c-2.2 0-3.5-1.3-3.5-3.5 2.2 0 3.5 1.3 3.5 3.5z"/><path d="M12 8.5c2.2 0 3.5-1.3 3.5-3.5-2.2 0-3.5 1.3-3.5 3.5z"/><path d="M12 13.5c-2.2 0-3.5-1.3-3.5-3.5 2.2 0 3.5 1.3 3.5 3.5z"/><path d="M12 13.5c2.2 0 3.5-1.3 3.5-3.5-2.2 0-3.5 1.3-3.5 3.5z"/><path d="M12 18.5c-2.2 0-3.5-1.3-3.5-3.5 2.2 0 3.5 1.3 3.5 3.5z"/><path d="M12 18.5c2.2 0 3.5-1.3 3.5-3.5-2.2 0-3.5 1.3-3.5 3.5z"/></svg>
          </span>
          <span class="nom-marque">Mercuriale</span>
        </a>
        <span class="sb-boulangerie" id="sb-boulangerie">{{ BOULANGERIE }}</span>
      </div>

      <a class="btn btn-principal btn-plein" href="#/scanner" :aria-current="courant('scanner')">
        <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9a2 2 0 0 1 2-2h1.6l1.2-1.8h6.4L16.4 7H18a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><circle cx="12" cy="13" r="3.2"/></svg>
        <span>Scanner / Importer</span>
      </a>

      <nav class="sb-nav" aria-label="Rubriques">
        <a class="sb-lien" href="#/" :aria-current="courant('aujourdhui')" :aria-label="etiquetteAujourdhui">
          <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11.2 12 4l8 7.2V19a1 1 0 0 1-1 1h-4v-5H9v5H5a1 1 0 0 1-1-1z"/></svg>
          <span>Aujourd'hui</span>
          <span class="sb-badge" :class="{ suspect }" :hidden="aTraiter === 0" aria-hidden="true">{{ aTraiter }}</span>
        </a>
        <a class="sb-lien" href="#/prix" :aria-current="courant('prix')">
          <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h6.2a1.5 1.5 0 0 1 1.06.44l6.8 6.8a1.5 1.5 0 0 1 0 2.12l-6.2 6.2a1.5 1.5 0 0 1-2.12 0l-6.8-6.8A1.5 1.5 0 0 1 4 11.7z"/><circle cx="8.5" cy="8.5" r="1.2"/></svg>
          <span>Mes prix</span>
        </a>
        <a class="sb-lien" href="#/historique" :aria-current="courant('historique')">
          <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2" fill="none"/></svg>
          <span>Historique</span>
        </a>
      </nav>

      <!-- Zone de dépôt : un clic ouvre le sélecteur de fichiers caché juste en dessous -->
      <button type="button" id="sb-dropzone" class="sb-dropzone" @click="champFichiers.click()">
        <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V4"/><path d="M7.5 8.5 12 4l4.5 4.5"/><path d="M5 14v4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-4"/></svg>
        <span>Glissez vos factures (photo ou PDF) ou cliquez ici</span>
      </button>
      <input ref="champFichiers" type="file" id="sb-input-fichiers" class="cache" accept="image/*,application/pdf" multiple tabindex="-1" aria-hidden="true" @change="auChoixFichiers">
    </aside>

    <div class="workspace">
      <!-- L'écran de la page. Les écrans n'ont pas d'élément enveloppe : leurs blocs
           sont les enfants directs de <main>, ce que vise l'animation d'entrée du CSS. -->
      <main id="ecran" ref="ecranEl" class="ecran" :class="classesEcran">
        <RouterView />
      </main>
    </div>
  </div>

  <!-- Plateau d'action fixé en bas : les écrans Décision et Valider y placent leurs boutons
       (composant PiedAction.vue) -->
  <div id="pied-action" ref="piedEl" class="pied-action" :hidden="!etat.pied" :inert="!!etat.sheet"></div>

  <!-- Barre d'onglets du téléphone (le CSS la cache sur ordinateur) -->
  <div id="nav-zone" class="nav-zone" :hidden="sansNav" :inert="!!etat.sheet">
    <nav ref="navBarre" class="nav" aria-label="Onglets">
      <span ref="navPastille" class="nav-pastille" aria-hidden="true"></span>
      <a class="onglet" href="#/" :aria-current="courant('aujourdhui')" :aria-label="etiquetteAujourdhui">
        <span class="onglet-ico">
          <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11.2 12 4l8 7.2V19a1 1 0 0 1-1 1h-4v-5H9v5H5a1 1 0 0 1-1-1z"/></svg>
          <span class="nav-badge" :class="{ suspect }" :hidden="aTraiter === 0" aria-hidden="true">{{ aTraiter }}</span>
        </span>
        <span>Aujourd'hui</span>
      </a>
      <a class="onglet" href="#/prix" :aria-current="courant('prix')">
        <span class="onglet-ico">
          <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h6.2a1.5 1.5 0 0 1 1.06.44l6.8 6.8a1.5 1.5 0 0 1 0 2.12l-6.2 6.2a1.5 1.5 0 0 1-2.12 0l-6.8-6.8A1.5 1.5 0 0 1 4 11.7z"/><circle cx="8.5" cy="8.5" r="1.2"/></svg>
        </span>
        <span>Mes prix</span>
      </a>
      <a class="onglet" href="#/historique" :aria-current="courant('historique')">
        <span class="onglet-ico">
          <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2" fill="none"/></svg>
        </span>
        <span>Historique</span>
      </a>
      <a class="nav-scanner" id="lien-scanner" href="#/scanner" :aria-current="courant('scanner')">
        <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9a2 2 0 0 1 2-2h1.6l1.2-1.8h6.4L16.4 7H18a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><circle cx="12" cy="13" r="3.2"/></svg>
        <span>Scanner</span>
      </a>
    </nav>
  </div>

  <!-- Racine des feuilles du bas (correction d'une ligne, changer de fournisseur) -->
  <div id="sheet-root" class="sheet-root" :hidden="!etat.sheet"></div>
  <!-- Zone lue à voix haute par les lecteurs d'écran (annoncer() dans etat.js) -->
  <div id="live-annonce" class="sr" aria-live="assertive">{{ etat.annonce }}</div>
</template>
