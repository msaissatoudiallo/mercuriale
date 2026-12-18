<!--
  Boutons du message de négociation, dans le plateau d'action : « Envoyer
  le message » (partage du téléphone) et « Copier » (ticket #21).

  Repris de boutonsPartageMessage() de la démo des CMO. Toujours une seule
  rangée : le plateau ne doit pas manger l'écran. Sans partage possible
  (souvent sur ordinateur), il ne reste qu'un grand bouton « Copier le message ».
  Mercuriale ne contacte jamais le fournisseur : c'est le boulanger qui envoie.
-->

<script setup>
import Icone from '../Icone.vue'
import { annoncer, etat } from '../../etat.js'
import { ICONE_COPIER, ICONE_NEGO, ICONE_OK } from '../../outils/icones.js'
import { noterMessageEnvoye } from '../../actions.js'

const props = defineProps({
  // Le texte du message à envoyer au commercial
  message: { type: String, required: true },
  // L'alerte du message : sert à noter qu'il est parti (test du 18/12)
  alerteId: { type: [Number, String], required: true },
  // Date d'envoi déjà notée : le bouton principal devient « Renvoyer »
  envoyeLe: { type: String, default: null },
})

// Le navigateur sait-il ouvrir le partage du téléphone ?
const partage = !!navigator.share

/** Copie le message dans le presse-papiers ; « Copié » s'affiche même si la copie est refusée, comme la démo. */
function copier() {
  const fini = () => {
    etat.copie = true
    annoncer('Message copié.')
    noterMessageEnvoye(props.alerteId)
  }
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(props.message).then(fini, fini)
  else fini()
}

/** Ouvre le partage du téléphone (SMS, WhatsApp, e-mail...). Une annulation n'est pas une erreur. */
function envoyer() {
  navigator.share({ text: props.message }).then(() => noterMessageEnvoye(props.alerteId), () => {})
}
</script>

<template>
  <div class="pied-ligne-message">
    <!-- Déjà envoyé : bouton discret, pour ne pas inviter à l'envoyer deux fois -->
    <button v-if="partage" type="button" :class="envoyeLe ? 'btn btn-plein' : 'btn btn-principal'" @click="envoyer">
      <Icone :d="ICONE_NEGO" :taille="20" couleur="#141418" />{{ envoyeLe ? 'Renvoyer' : 'Envoyer le message' }}
    </button>
    <button
      type="button"
      :class="partage ? 'btn btn-copier' : 'btn btn-principal btn-plein'"
      :aria-label="etat.copie ? 'Message copié' : 'Copier le message'"
      @click="copier"
    >
      <Icone :d="etat.copie ? ICONE_OK : ICONE_COPIER" :taille="19" couleur="#141418" />
      <span class="btn-copier-lib">{{ partage ? (etat.copie ? 'Copié' : 'Copier') : (etat.copie ? 'Message copié' : 'Copier le message') }}</span>
    </button>
  </div>
</template>
