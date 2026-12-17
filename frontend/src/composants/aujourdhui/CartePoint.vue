<!--
  Carte « Le point de la semaine » d'Aujourd'hui : le résumé du lundi
  (ticket #21).

  Repris de blocPointSemaine() de la démo des CMO. « OK, lu » la fait
  disparaître.
-->

<script setup>
import { ref } from 'vue'
import { repondre } from '../../actions.js'
import { charger } from '../../etat.js'

defineProps({
  // Le résumé de la semaine (forme de la démo : id, message)
  resume: { type: Object, required: true },
})

// Vrai après le clic : le bouton est désactivé pendant l'envoi
const envoi = ref(false)

/** « OK, lu » : le résumé est marqué comme lu, puis les données sont rechargées. */
function lu(id) {
  envoi.value = true
  repondre(id, 'vu').finally(() => charger())
}
</script>

<template>
  <section class="carte-point" aria-label="Le point de la semaine">
    <div class="carte-point-tete">
      <span class="carte-point-titre">Le point de la semaine</span>
    </div>
    <p>{{ resume.message }}</p>
    <button type="button" class="btn-texte gauche" :disabled="envoi" @click="lu(resume.id)">OK, lu</button>
  </section>
</template>
