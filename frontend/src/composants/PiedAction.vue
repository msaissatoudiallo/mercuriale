<!--
  Plateau d'action fixé en bas de l'écran (ticket #21).

  Les écrans Décision et Valider y mettent leurs boutons (Négocier, Changer,
  Garder ; Valider, Refuser). Dans la démo des CMO, afficher() remplissait la
  zone #pied-action ; ici, l'écran écrit simplement :
      <PiedAction> ...ses boutons... </PiedAction>
  et le contenu est déplacé dans #pied-action, en dehors de <main>.

  Choix : Teleport plutôt que de remonter les boutons à la coque, pour que
  chaque écran garde ses boutons à côté de sa logique.
-->

<script setup>
import { onBeforeUnmount, onMounted } from 'vue'
import { etat } from '../etat.js'

const props = defineProps({
  // Plateau court (un seul rang de boutons) : moins de marge sous l'écran
  court: { type: Boolean, default: false },
})

// La coque montre le plateau tant que cet écran est affiché
onMounted(() => {
  etat.pied = { court: props.court }
})
onBeforeUnmount(() => {
  etat.pied = null
})
</script>

<template>
  <!-- defer : attend que la coque ait dessiné #pied-action avant d'y déplacer le contenu -->
  <Teleport defer to="#pied-action">
    <slot />
  </Teleport>
</template>
