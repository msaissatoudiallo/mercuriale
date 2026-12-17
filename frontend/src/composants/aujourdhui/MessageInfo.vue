<!--
  Encadré d'information d'Aujourd'hui : « Déjà enregistré », « Lecture
  impossible »... (ticket #21).

  Repris de blocsMessages() de la démo des CMO. « OK, compris » marque le
  message comme lu : il disparaît.
-->

<script setup>
import { ref } from 'vue'
import Icone from '../Icone.vue'
import { repondre } from '../../actions.js'
import { charger } from '../../etat.js'
import { ICONE_INFO } from '../../outils/icones.js'

defineProps({
  // Le message (forme de la démo : id, genre, message)
  message: { type: Object, required: true },
})

// Titre de l'encadré selon le genre du message
const GENRE_MESSAGE = { doublon: 'Déjà enregistré', illisible: 'Lecture impossible' }

// Vrai après le clic : le bouton est désactivé pendant l'envoi (pas de double clic)
const envoi = ref(false)

/** « OK, compris » : le message est marqué comme lu, puis les données sont rechargées. */
function compris(id) {
  envoi.value = true
  repondre(id, 'vu').finally(() => charger())
}
</script>

<template>
  <div class="encadre-info" role="status">
    <span class="encadre-info-titre"><Icone :d="ICONE_INFO" :taille="15" />{{ GENRE_MESSAGE[message.genre] || 'Message' }}</span>
    <p class="encadre-info-msg">{{ message.message || '' }}</p>
    <button type="button" class="btn-texte gauche" :disabled="envoi" @click="compris(message.id)">OK, compris</button>
  </div>
</template>
