<!--
  Bouton rond « Actualiser », à droite du titre sur ordinateur (ticket #21).

  Repris de boutonActualiser() de la démo des CMO. Sur téléphone, il n'y a
  rien à droite du titre : les données se remettent à jour toutes seules.
  Pendant le chargement, l'icône tourne (classe « tourne » du CSS).
-->

<script setup>
import { computed } from 'vue'
import Icone from './Icone.vue'
import { charger, etat } from '../etat.js'
import { ICONE_ACTUALISER } from '../outils/icones.js'

// Texte lu par les lecteurs d'écran et affiché au survol : avec l'heure de la dernière mise à jour
const libelle = computed(() => {
  if (etat.chargement) return 'Mise à jour en cours'
  const heure = etat.majA ? etat.majA.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' }) : ''
  return 'Actualiser' + (heure ? ' (à jour à ' + heure + ')' : '')
})
</script>

<template>
  <button
    type="button"
    class="bouton-rond"
    :class="{ tourne: etat.chargement }"
    :aria-label="libelle"
    :title="libelle"
    @click="charger()"
  >
    <Icone :d="ICONE_ACTUALISER" :taille="19" couleur="#141418" />
  </button>
</template>
