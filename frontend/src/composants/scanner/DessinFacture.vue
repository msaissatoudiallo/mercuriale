<!--
  Petit dessin de facture dans le viseur du Scanner (décoratif) (ticket #21).
  Repris de dessinFacture() de la démo des CMO : mêmes rectangles, mêmes couleurs.
-->

<script setup>
// [x, y, largeur, hauteur, couleur, arrondi] : la feuille, l'en-tête, les lignes, le total
const RECTANGLES = [
  [0, 0, 120, 150, '#FFFDF8', 7],
  [14, 15, 40, 8, '#141418', 2], [86, 15, 20, 8, '#E8E4DC', 2],
  [14, 30, 54, 4, '#D5D0C6', 2], [14, 38, 36, 4, '#E8E4DC', 2],
  [14, 54, 92, 1.5, '#E8E4DC', 0],
  [14, 63, 46, 5, '#D5D0C6', 2.5], [84, 63, 22, 5, '#D5D0C6', 2.5],
  [14, 77, 56, 5, '#D5D0C6', 2.5], [78, 74.5, 28, 10, '#FFC93C', 5],
  [14, 91, 40, 5, '#D5D0C6', 2.5], [84, 91, 22, 5, '#D5D0C6', 2.5],
  [14, 105, 50, 5, '#D5D0C6', 2.5], [84, 105, 22, 5, '#D5D0C6', 2.5],
  [14, 119, 92, 1.5, '#E8E4DC', 0],
  [62, 128, 44, 8, '#141418', 2],
]
</script>

<template>
  <svg viewBox="0 0 120 150" class="viseur-feuille" aria-hidden="true" focusable="false">
    <rect v-for="(r, i) in RECTANGLES" :key="i" :x="r[0]" :y="r[1]" :width="r[2]" :height="r[3]" :fill="r[4]" :rx="r[5]" />
  </svg>
</template>
