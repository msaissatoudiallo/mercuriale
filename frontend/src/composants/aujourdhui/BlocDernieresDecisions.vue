<!--
  Liste « Dernières décisions » d'Aujourd'hui (ticket #21).

  Repris de blocDernieresDecisions() de la démo des CMO. Une décision dont
  l'alerte est encore connue se rouvre (pour changer d'avis) ; sinon, la
  ligne est seulement affichée.
-->

<script setup>
import Icone from '../Icone.vue'
import { etat } from '../../etat.js'
import { CHEVRON } from '../../outils/icones.js'
import { court, dateFr, sansOrphelin } from '../../outils/formats.js'

defineProps({
  // Les décisions prises (donnees.decisions)
  decisions: { type: Array, required: true },
})

// Libellé court de chaque choix, pour la pastille
const CHOIX_COURT = { 'Négocier': 'À négocier', 'Changer de fournisseur': 'Changement', 'Garder': 'Gardé' }
</script>

<template>
  <section class="section-bloc" aria-label="Dernières décisions">
    <div class="section-tete"><h2>Dernières décisions</h2></div>
    <div class="carte liste">
      <!-- Une décision cliquable est un lien <a>, sinon une simple <div> -->
      <component
        :is="x.alerte ? 'a' : 'div'"
        v-for="x in decisions"
        :key="x.decision_id || x.alerte_id"
        :class="x.alerte ? 'rang' : 'rang statique'"
        style="min-height: 60px"
        :href="x.alerte ? '#/decision/' + x.alerte_id : null"
        @click="x.alerte && (etat.origineRetour = '#/')"
      >
        <span class="rang-corps">
          <span class="rang-ligne1">
            <span class="rang-titre" style="font-size: 16px">{{ sansOrphelin(x.produit) }}</span>
            <span class="pastille neutre">{{ CHOIX_COURT[x.choix] || x.choix }}</span>
          </span>
          <span class="rang-sous">{{ court(x.fournisseur) + ' · ' + dateFr(x.date) }}</span>
        </span>
        <Icone v-if="x.alerte" :d="CHEVRON" :taille="16" couleur="#666570" :epaisseur="2.3" />
      </component>
    </div>
  </section>
</template>
