<!--
  Icône au trait, à partir d'un tracé SVG (ticket #21).

  Même rendu que la fonction icone() de la démo des CMO : un SVG de 24 x 24,
  trait arrondi, couleur du texte par défaut. Le tracé est une chaîne qui
  contient plusieurs morceaux séparés par « M » : chacun devient un <path>.
  Les tracés sont dans src/outils/icones.js.
-->

<script setup>
import { computed } from 'vue'

const props = defineProps({
  // Tracé SVG, par exemple ICONE_OK ou iconeProduit('beurre')
  d: { type: String, required: true },
  // Taille en pixels (largeur = hauteur), 22 comme dans la démo
  taille: { type: [Number, String], default: 22 },
  // Couleur du trait ; « currentColor » reprend la couleur du texte autour
  couleur: { type: String, default: 'currentColor' },
  // Épaisseur du trait
  epaisseur: { type: [Number, String], default: 2 },
})

/**
 * Découpe le tracé en morceaux, comme la démo : « M1 2 M3 4 » donne
 * ['M1 2', 'M3 4']. Choix : plusieurs <path> plutôt qu'un seul, pour
 * dessiner exactement comme la démo (certains morceaux se superposent).
 */
const morceaux = computed(() =>
  String(props.d).split(' M').map((morceau, i) => (i ? 'M' : '') + morceau),
)
</script>

<template>
  <!-- aria-hidden : l'icône est décorative, le texte à côté porte le sens -->
  <svg
    :width="taille"
    :height="taille"
    viewBox="0 0 24 24"
    fill="none"
    :stroke="couleur"
    :stroke-width="epaisseur"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path v-for="(morceau, i) in morceaux" :key="i" :d="morceau" />
  </svg>
</template>
