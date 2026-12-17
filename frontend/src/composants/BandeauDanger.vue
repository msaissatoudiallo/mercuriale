<!--
  Bandeau rouge d'alerte : erreur de connexion, document suspect (ticket #21).

  Repris de bandeauDanger() de la démo des CMO. role="alert" : un lecteur
  d'écran le lit dès qu'il apparaît.
-->

<script setup>
import Icone from './Icone.vue'
import { ICONE_BOUCLIER } from '../outils/icones.js'

defineProps({
  // Titre en gras (facultatif)
  titre: { type: String, default: '' },
  // Message explicatif
  message: { type: String, required: true },
})
</script>

<template>
  <div class="bandeau-danger" role="alert">
    <span class="bandeau-danger-ico" aria-hidden="true">
      <Icone :d="ICONE_BOUCLIER" :taille="20" couleur="#FFFFFF" :epaisseur="2.2" />
    </span>
    <div class="bandeau-danger-texte">
      <span v-if="titre" class="bandeau-danger-titre">{{ titre }}</span>
      <span class="bandeau-danger-msg">{{ message }}</span>
    </div>
  </div>
</template>
