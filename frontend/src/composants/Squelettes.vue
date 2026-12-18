<!--
  Blocs gris animés affichés pendant le chargement (ticket #21).

  Repris de squelettes() de la démo des CMO : ils annoncent la forme de
  l'écran avant l'arrivée des données, au lieu d'une page vide.
-->

<script setup>
defineProps({
  // Nombre de lignes grises dans la carte
  nombre: { type: Number, default: 3 },
  // Vrai pour ajouter le grand bloc du haut (carte « à gagner » d'Aujourd'hui)
  avecHero: { type: Boolean, default: false },
})
</script>

<template>
  <!-- aria-busy : les lecteurs d'écran savent que la zone se remplit -->
  <div style="display: flex; flex-direction: column; gap: 16px" aria-busy="true">
    <span class="sr">Chargement en cours</span>
    <div v-if="avecHero" class="squelette-hero"></div>
    <div class="carte liste">
      <div v-for="n in nombre" :key="n" class="squelette"></div>
    </div>
  </div>
</template>
