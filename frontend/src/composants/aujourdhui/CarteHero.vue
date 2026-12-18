<!--
  Grande carte sombre en haut d'Aujourd'hui : ce que le boulanger peut gagner
  par mois en agissant sur ses alertes (ticket #21).

  Repris de blocHero() et animerCompteur() de la démo des CMO :
    - le montant « à gagner » compte de 0 jusqu'à sa valeur au premier
      affichage, puis de l'ancien vers le nouveau montant s'il change ;
    - les hausses de la semaine en une phrase ;
    - deux pilules (« 1 à valider », « 2 à décider ») qui font défiler la page
      jusqu'à la bonne liste.
  S'il n'y a rien à gagner, la carte passe en version « calme » : « Prix stables ».
-->

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { etat } from '../../etat.js'
import { defiler, estSuspect, eur0, listeNaturelle } from '../../outils/formats.js'

const props = defineProps({
  // Les données d'Aujourd'hui (semaine, a_valider, a_decider)
  donnees: { type: Object, required: true },
})

// Vrai si l'utilisateur a demandé moins d'animations
const REDUIT = window.matchMedia('(prefers-reduced-motion: reduce)')

// Résumé de la semaine, avec des valeurs vides par défaut si le serveur n'en donne pas
const semaine = computed(() => props.donnees.semaine || { hausse_mensuelle: 0, a_gagner: 0, produits: [] })
const gagner = computed(() => Number(semaine.value.a_gagner) || 0)
const nbValider = computed(() => (props.donnees.a_valider || []).length)
const nbDecider = computed(() => (props.donnees.a_decider || []).length)
// Un document suspect : le point de la pilule « à valider » passe au rouge
const aSuspect = computed(() => (props.donnees.a_valider || []).some(estSuspect))

// Phrase sur les hausses de la semaine
const hausses = computed(() => {
  const s = semaine.value
  return s.produits && s.produits.length
    ? 'Hausses cette semaine : +' + eur0(s.hausse_mensuelle) + '/mois (' + listeNaturelle(s.produits).toLowerCase() + ').'
    : 'Aucune hausse cette semaine.'
})

// Texte du grand chiffre : change pendant l'animation du compteur
const texteChiffre = ref(eur0(gagner.value))
// « l » (long) au-delà de 8 caractères : le CSS réduit un peu la taille du chiffre
const longueur = computed(() => (eur0(gagner.value).length > 8 ? 'l' : 'c'))

// Identifiants des animations en cours, pour les arrêter si l'écran est quitté
let minuteur = null
let image = null

/**
 * Fait défiler le chiffre de « depart » à « cible » en 720 ms, en ralentissant
 * à la fin (courbe « ease-out »). Repris de animerCompteur() de la démo.
 */
function animerCompteur(cible, depart) {
  if (REDUIT.matches || cible <= 0 || depart === cible) {
    texteChiffre.value = eur0(cible)
    return
  }
  const debut = performance.now()
  const duree = 720
  const etape = (maintenant) => {
    const t = Math.min(1, (maintenant - debut) / duree)
    const adouci = 1 - Math.pow(1 - t, 4)
    texteChiffre.value = eur0(Math.round(depart + (cible - depart) * adouci))
    if (t < 1) image = requestAnimationFrame(etape)
    else texteChiffre.value = eur0(cible)
  }
  image = requestAnimationFrame(etape)
}

/**
 * Lance le compteur si besoin : depuis 0 au tout premier affichage, ensuite
 * seulement si le montant a changé, en partant de l'ancien. Comme la démo,
 * on retient dans l'état partagé ce qui a déjà été animé.
 */
function lancerCompteur() {
  const montant = gagner.value
  const depart = etat.heroAnimeFait ? Number(etat.dernierHeroMontant) || 0 : 0
  const doitAnimer = !etat.heroAnimeFait || etat.dernierHeroMontant !== montant
  // Un peu plus tard au tout premier affichage : le compteur part après l'arrivée de la carte
  const delai = etat.heroAnimeFait ? 20 : 240
  etat.heroAnimeFait = true
  etat.dernierHeroMontant = montant
  if (montant > 0 && doitAnimer && !REDUIT.matches) {
    texteChiffre.value = eur0(depart)
    minuteur = setTimeout(() => animerCompteur(montant, depart), delai)
  } else {
    texteChiffre.value = eur0(montant)
  }
}

onMounted(lancerCompteur)
// Une décision change le montant : le compteur glisse de l'ancien au nouveau
watch(gagner, lancerCompteur)
onBeforeUnmount(() => {
  clearTimeout(minuteur)
  cancelAnimationFrame(image)
})

/** Pilule « à valider » ou « à décider » : fait défiler jusqu'à la liste. */
function allerA(id) {
  defiler(document.getElementById(id), 'start')
}
</script>

<template>
  <section class="carte-hero" :class="{ calme: gagner <= 0 }" aria-label="Résumé des prix">
    <!-- Lueur de braise et éclat : purement décoratifs, animés par le CSS -->
    <span class="hero-braise" aria-hidden="true"></span>
    <span class="hero-eclat" aria-hidden="true"></span>
    <span class="hero-label">{{ gagner > 0 ? 'À gagner en agissant sur vos alertes' : 'Vos prix fournisseurs' }}</span>
    <div class="hero-valeur">
      <span v-if="gagner > 0" class="hero-chiffre" :data-long="longueur">{{ texteChiffre }}</span>
      <span v-else class="hero-chiffre mots">Prix <em>stables</em></span>
      <span v-if="gagner > 0" class="hero-unite">par mois</span>
    </div>
    <p class="hero-detail">{{ gagner > 0 ? hausses : 'Aucune hausse, rien à négocier. Mercuriale surveille chaque nouvelle facture.' }}</p>
    <div v-if="nbValider > 0 || nbDecider > 0" class="hero-raccourcis">
      <button v-if="nbValider > 0" type="button" class="hero-pilule" @click="allerA('sec-valider')">
        <span class="hero-pilule-point" :style="{ background: aSuspect ? 'var(--danger-vif)' : 'var(--ambre-vif)' }" aria-hidden="true"></span>{{ nbValider }} à valider
      </button>
      <button v-if="nbDecider > 0" type="button" class="hero-pilule" @click="allerA('sec-decider')">
        <span class="hero-pilule-point" style="background: var(--beurre)" aria-hidden="true"></span>{{ nbDecider }} à décider
      </button>
    </div>
  </section>
</template>
