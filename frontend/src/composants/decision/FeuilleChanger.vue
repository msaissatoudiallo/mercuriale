<!--
  Feuille de confirmation « Passer chez ... ? » de l'écran Décision (ticket #21).

  Repris de corpsSheetChanger() de la démo des CMO. Elle s'ouvre seulement
  quand l'alerte porte des doutes (« À savoir avant de changer ») : le
  boulanger les lit avant de confirmer.
-->

<script setup>
import FeuilleBas from '../FeuilleBas.vue'
import Icone from '../Icone.vue'
import { court, eur0 } from '../../outils/formats.js'
import { ICONE_FERMER, ICONE_INFO } from '../../outils/icones.js'

defineProps({
  // L'alerte concernée (fournisseur_moins_cher, economie_mensuelle, doutes)
  alerte: { type: Object, required: true },
})

// « confirmer » : il passe chez l'autre fournisseur ; « fermer » : il renonce
const emit = defineEmits(['confirmer', 'fermer'])
</script>

<template>
  <FeuilleBas @fermer="emit('fermer')">
    <div class="sheet-tete">
      <div style="min-width: 0">
        <h2 id="sheet-titre">Passer chez {{ court(alerte.fournisseur_moins_cher) }} ?</h2>
        <div v-if="Number(alerte.economie_mensuelle) > 0" class="rang-sous" style="margin-top: 4px; color: var(--pistache); font-weight: 700">
          {{ eur0(alerte.economie_mensuelle) }} à gagner par mois
        </div>
      </div>
      <button type="button" class="bouton-rond" aria-label="Fermer" @click="emit('fermer')">
        <Icone :d="ICONE_FERMER" :taille="20" couleur="#141418" />
      </button>
    </div>
    <div class="encadre-info">
      <span class="encadre-info-titre"><Icone :d="ICONE_INFO" :taille="15" />À savoir avant de changer</span>
      <p class="encadre-info-msg">{{ alerte.doutes }}</p>
    </div>
    <div class="pied-ligne-actions" style="padding-top: 4px">
      <button type="button" class="btn btn-principal btn-plein" @click="emit('confirmer')">Oui, passer chez {{ court(alerte.fournisseur_moins_cher) }}</button>
      <button type="button" class="btn-texte btn-plein" @click="emit('fermer')">Annuler</button>
    </div>
  </FeuilleBas>
</template>
