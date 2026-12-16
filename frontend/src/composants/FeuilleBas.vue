<!--
  Feuille qui monte du bas de l'écran (téléphone) ou fenêtre au centre
  (ordinateur) : confirmation « Passer chez... ? », correction d'une ligne
  (ticket #21).

  Repris de monterSheet() et fermerSheet() de la démo des CMO :
    - un voile sombre derrière, qui ferme la feuille au clic ;
    - la page derrière ne défile plus pendant que la feuille est ouverte ;
    - le focus va sur la feuille, puis revient au bouton qui l'a ouverte.
  La coque rend le reste de la page inerte (attribut inert) et ferme la
  feuille avec Échap, en remettant etat.sheet à null.

  Choix : Teleport vers #sheet-root, hors de <main>, pour que la feuille
  passe au-dessus de tout, plateau d'action et barre d'onglets compris.
-->

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

defineProps({
  // Identifiant du titre de la feuille, lu par les lecteurs d'écran
  titreId: { type: String, default: 'sheet-titre' },
})

const emit = defineEmits(['fermer'])

// La feuille elle-même, pour lui donner le focus
const feuille = ref(null)
// Le bouton qui a ouvert la feuille : il retrouve le focus à la fermeture
let declencheur = null

onMounted(async () => {
  declencheur = document.activeElement
  document.body.style.overflow = 'hidden'
  // Teleport « defer » : la feuille n'existe qu'après le prochain rendu
  await nextTick()
  feuille.value?.focus()
})

onBeforeUnmount(() => {
  document.body.style.overflow = ''
  if (declencheur && declencheur.isConnected) declencheur.focus()
})
</script>

<template>
  <Teleport defer to="#sheet-root">
    <div class="sheet-backdrop" @click="emit('fermer')"></div>
    <div ref="feuille" class="sheet" role="dialog" aria-modal="true" :aria-labelledby="titreId" tabindex="-1">
      <div class="sheet-poignee" aria-hidden="true"></div>
      <slot />
    </div>
  </Teleport>
</template>
