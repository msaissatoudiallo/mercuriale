<!--
  Écran « Aujourd'hui » : la page d'accueil du boulanger (ticket #21).

  Repris de ecranAujourdhui() de la démo des CMO (mini-app/index.html,
  lignes 3933 à 3990) :
    - le titre avec la date du jour (et l'heure de mise à jour sur ordinateur) ;
    - la carte « à gagner » ;
    - les listes À valider et À décider ;
    - les messages, le point de la semaine, les dernières décisions.
  Sur ordinateur, deux colonnes : ce qu'il y a à faire à gauche, les
  informations à droite. Sur téléphone, une seule colonne, en commençant par
  ce qu'il y a à faire.

  Pas d'élément enveloppe : chaque bloc est un enfant direct de <main id="ecran">,
  ce que vise l'animation d'entrée du CSS.
-->

<script setup>
import { computed } from 'vue'
import BandeauDanger from '../composants/BandeauDanger.vue'
import BoutonActualiser from '../composants/BoutonActualiser.vue'
import Squelettes from '../composants/Squelettes.vue'
import BlocADecider from '../composants/aujourdhui/BlocADecider.vue'
import BlocAValider from '../composants/aujourdhui/BlocAValider.vue'
import BlocDernieresDecisions from '../composants/aujourdhui/BlocDernieresDecisions.vue'
import CarteHero from '../composants/aujourdhui/CarteHero.vue'
import CartePoint from '../composants/aujourdhui/CartePoint.vue'
import MessageInfo from '../composants/aujourdhui/MessageInfo.vue'
import { charger, etat } from '../etat.js'

// Les données à afficher (null tant qu'elles ne sont pas arrivées)
const d = computed(() => etat.donnees)

// Sous-titre : « Mercredi 16 décembre », plus l'heure de mise à jour sur ordinateur
const sousTitre = computed(() => {
  let date = new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })
  date = date.charAt(0).toUpperCase() + date.slice(1)
  const heure = etat.majA ? etat.majA.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' }) : ''
  return date + (heure && !etat.mobile ? ' · à jour à ' + heure : '')
})

// Listes, vides par défaut si le serveur ne les donne pas
const aValider = computed(() => (d.value && d.value.a_valider) || [])
const aDecider = computed(() => (d.value && d.value.a_decider) || [])
const infos = computed(() => (d.value && d.value.infos) || [])
const decisions = computed(() => (d.value && d.value.decisions) || [])
const resume = computed(() => (d.value && d.value.resume_semaine && d.value.resume_semaine.message ? d.value.resume_semaine : null))

// Sur téléphone, une lecture impossible reste en haut (il faut reprendre la
// photo) ; les simples informations passent sous les listes. Choix de la démo.
const messagesAFaire = computed(() => infos.value.filter((m) => m.genre === 'illisible'))
const messagesInfo = computed(() => infos.value.filter((m) => m.genre !== 'illisible'))

// Deux colonnes seulement sur ordinateur, et s'il y a quelque chose à mettre à droite
const deuxColonnes = computed(() => !etat.mobile && (infos.value.length > 0 || !!resume.value || decisions.value.length > 0))
</script>

<template>
  <div class="entete-page">
    <div class="entete-page-texte">
      <h1>Aujourd'hui</h1>
      <span class="sous-titre">{{ sousTitre }}</span>
    </div>
    <BoutonActualiser v-if="!etat.mobile" />
  </div>

  <!-- Le serveur ne répond pas et il n'y a rien à montrer -->
  <template v-if="etat.erreur && !d">
    <BandeauDanger titre="Connexion impossible" :message="etat.erreur" />
    <button type="button" class="btn btn-principal" @click="charger()">Réessayer</button>
  </template>

  <!-- Chargement en cours -->
  <Squelettes v-else-if="!d" :nombre="3" avec-hero />

  <!-- Ordinateur : deux colonnes -->
  <div v-else-if="deuxColonnes" class="grille-auj">
    <div class="grille-col">
      <CarteHero :donnees="d" />
      <BlocAValider v-if="aValider.length" :documents="aValider" />
      <BlocADecider :alertes="aDecider" />
    </div>
    <div class="grille-col">
      <MessageInfo v-for="m in infos" :key="m.id" :message="m" />
      <CartePoint v-if="resume" :resume="resume" />
      <BlocDernieresDecisions v-if="decisions.length" :decisions="decisions" />
    </div>
  </div>

  <!-- Téléphone : une colonne, ce qu'il y a à faire d'abord -->
  <template v-else>
    <CarteHero :donnees="d" />
    <MessageInfo v-for="m in messagesAFaire" :key="m.id" :message="m" />
    <BlocAValider v-if="aValider.length" :documents="aValider" />
    <BlocADecider :alertes="aDecider" />
    <MessageInfo v-for="m in messagesInfo" :key="m.id" :message="m" />
    <CartePoint v-if="resume" :resume="resume" />
    <BlocDernieresDecisions v-if="decisions.length" :decisions="decisions" />
  </template>
</template>
