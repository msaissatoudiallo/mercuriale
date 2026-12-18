<!--
  Liste « À décider » d'Aujourd'hui : les alertes de prix qui attendent la
  décision du boulanger (ticket #21).

  Repris de blocADecider() de la démo des CMO. Chaque alerte ouvre l'écran
  Décision ; son retour ramène à Aujourd'hui. Sous chaque alerte, « Négocier »
  et « Changer de fournisseur » décident en un geste (ticket #49).
-->

<script setup>
import ActionsDirectes from '../ActionsDirectes.vue'
import Icone from '../Icone.vue'
import LogoProduit from '../LogoProduit.vue'
import PastilleAlerte from '../PastilleAlerte.vue'
import { etat } from '../../etat.js'
import { CHEVRON } from '../../outils/icones.js'
import { sansOrphelin, sousTitreAlerte } from '../../outils/formats.js'

defineProps({
  // Les alertes à décider (donnees.a_decider)
  alertes: { type: Array, required: true },
})
</script>

<template>
  <section id="sec-decider" class="section-bloc" aria-label="À décider">
    <div class="section-tete">
      <h2>À décider</h2>
      <span v-if="alertes.length" class="compteur">{{ alertes.length }} alerte{{ alertes.length > 1 ? 's' : '' }}</span>
    </div>
    <div class="carte liste">
      <template v-if="alertes.length">
        <template v-for="a in alertes" :key="a.id">
          <a
            class="rang"
            :href="'#/decision/' + a.id"
            @click="etat.origineRetour = '#/'"
          >
            <span class="tuile beurre" aria-hidden="true"><LogoProduit :nom="a.produit" /></span>
            <span class="rang-corps">
              <span class="rang-ligne1">
                <span class="rang-titre">{{ sansOrphelin(a.produit) }}</span>
                <PastilleAlerte :alerte="a" />
              </span>
              <span class="rang-ligne2">
                <span class="rang-sous">{{ sousTitreAlerte(a) }}</span>
              </span>
            </span>
            <Icone :d="CHEVRON" :taille="17" couleur="#666570" :epaisseur="2.3" />
          </a>
          <ActionsDirectes :suivi="{ alerte: a, id: a.id, choix: null }" origine="#/" />
        </template>
      </template>
      <div v-else class="vide">Rien à décider pour l'instant. Scannez une facture pour mettre vos prix à jour.</div>
    </div>
  </section>
</template>
