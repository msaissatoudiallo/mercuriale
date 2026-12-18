<!--
  Bouton « Voir le document envoyé » et aperçu du document (photo ou PDF),
  sur l'écran Valider (ticket #21).

  Repris de blocApercuDocument() de la démo des CMO : le boulanger compare
  ce que Mercuriale a lu avec le papier, sans quitter l'écran.
  #73 (retour d'Audrey) : en mode réel, le bouton n'apparaît que si le
  document a été envoyé depuis ce navigateur ; sinon, une phrase invite à
  comparer avec le papier (le serveur ne garde pas les photos).
-->

<script setup>
import { computed } from 'vue'
import Icone from '../Icone.vue'
import { apercuDisponible, basculerApercu } from '../../actions.js'
import { etat } from '../../etat.js'
import { ICONE_PHOTO } from '../../outils/icones.js'

const props = defineProps({
  // Identifiant du document
  id: { type: [String, Number], required: true },
})

// État de l'aperçu : null (jamais ouvert), ou { statut, ouvert, url, pdf }
const a = computed(() => etat.apercus[props.id] || null)
// La photo est-elle sur cet appareil ? Sinon, pas de bouton qui ne montrerait rien
const disponible = computed(() => apercuDisponible(props.id))
</script>

<template>
  <p v-if="!disponible" class="note-bas" style="margin: 0">Comparez avec votre facture papier : Mercuriale ne garde pas vos photos après la lecture.</p>
  <button v-else type="button" class="btn btn-compact btn-plein" :aria-expanded="a && a.ouvert ? 'true' : 'false'" @click="basculerApercu(id)">
    <Icone :d="ICONE_PHOTO" :taille="19" couleur="#141418" />{{ a && a.ouvert ? 'Masquer le document' : 'Voir le document envoyé' }}
  </button>
  <template v-if="disponible && a && a.ouvert">
    <div v-if="a.statut === 'charge'" class="squelette" style="height: 240px; margin: 0"></div>
    <div v-else-if="a.statut === 'ok'" class="apercu-doc">
      <template v-if="a.pdf">
        <iframe :src="a.url" title="Document envoyé"></iframe>
        <a class="btn-texte btn-plein" :href="a.url" target="_blank" rel="noopener">Ouvrir le PDF en grand</a>
      </template>
      <a v-else :href="a.url" target="_blank" rel="noopener" aria-label="Ouvrir la photo en grand"><img :src="a.url" alt="Photo du document envoyé" /></a>
    </div>
    <!-- non-garde (mode réel, #19) : la photo n'est gardée qu'en mémoire pendant la lecture (RGPD) -->
    <div v-else-if="a.statut === 'non-garde'" class="carte vide">Mercuriale ne garde pas vos photos après la lecture (protection des données) : comparez avec votre document papier.</div>
    <div v-else class="carte vide">{{ a.statut === 'absent' ? 'Aperçu indisponible pour ce document (envoyé avant la mise à jour, ou trop lourd).' : "L'aperçu n'a pas pu être chargé." }}</div>
  </template>
</template>
