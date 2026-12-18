<!--
  État de la connexion au serveur, affiché dans le bandeau noir du haut (ticket #8).

  Critères du ticket : « API OK » quand le serveur répond, et un message
  d'erreur compréhensible quand il ne répond pas.

  Choix de place : le bandeau du haut existe déjà sur tous les écrans (coque de
  la démo des CMO). On y ajoute une petite pastille plutôt qu'un nouvel
  élément, pour ne pas toucher au design des écrans.
  Rien ne s'affiche si VITE_API_URL n'est pas réglée (démo sans serveur).
-->

<script setup>
import { computed } from 'vue'
import { verifierApi } from '../api.js'
import { etat } from '../etat.js'

// Texte court de la pastille, selon l'état de la connexion (voir api.js)
const TEXTES = {
  verif: 'Connexion au serveur…',
  reveil: 'Réveil du serveur (jusqu’à 1 min)…',
  ok: 'API OK',
  erreur: 'Serveur injoignable',
}

const texte = computed(() => TEXTES[etat.api] || '')
</script>

<template>
  <!-- role="status" : un lecteur d'écran annonce le changement (« API OK »)
       sans interrompre l'utilisateur -->
  <span v-if="texte" class="etat-api" :class="'etat-api-' + etat.api" role="status">
    <span class="etat-api-point" aria-hidden="true"></span>
    <span>{{ texte }}</span>
    <button v-if="etat.api === 'erreur'" type="button" @click="verifierApi">Réessayer</button>
  </span>
  <!-- Le message complet, sur sa propre ligne du bandeau : il dit quoi faire -->
  <span v-if="etat.api === 'erreur' && etat.apiMessage" class="etat-api-message">{{ etat.apiMessage }}</span>
</template>
