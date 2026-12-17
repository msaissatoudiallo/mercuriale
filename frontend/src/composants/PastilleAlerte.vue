<!--
  Pastille d'une alerte dans les listes : ce que coûte la hausse ou ce qu'on
  peut gagner ailleurs (ticket #21).

  Repris de pastilleAlerte() de la démo des CMO. Une couleur par sens :
  framboise (« hausse ») pour ce qui coûte plus, pistache (« baisse ») pour
  ce qu'on peut gagner.
-->

<script setup>
import { computed } from 'vue'
import Icone from './Icone.vue'
import { FLECHE_HAUT } from '../outils/icones.js'
import { eur0, signe } from '../outils/formats.js'

const props = defineProps({
  // L'alerte (forme des données de la démo : variation_pct, impact_mensuel...)
  alerte: { type: Object, required: true },
})

// Quel cas afficher : une hausse qui coûte, une économie possible, un simple écart, ou rien
const cas = computed(() => {
  const a = props.alerte
  if (Number(a.variation_pct) > 0 && Number(a.impact_mensuel) > 0) return 'hausse'
  if (Number(a.economie_mensuelle) > 0) return 'economie'
  if (a.ecart_pct) return 'ecart'
  return null
})
</script>

<template>
  <!-- Contenu écrit sur une seule ligne : pas d'espace parasite autour du texte, comme dans la démo -->
  <span v-if="cas === 'hausse'" class="pastille hausse"><Icone :d="FLECHE_HAUT" :taille="13" couleur="#B51B4C" :epaisseur="2.6" />+{{ eur0(alerte.impact_mensuel) }}/mois<span class="sr"> de hausse par mois</span></span>
  <span v-else-if="cas === 'economie'" class="pastille baisse">{{ eur0(alerte.economie_mensuelle) }}/mois<span class="sr"> à gagner chez un autre fournisseur</span></span>
  <span v-else-if="cas === 'ecart'" class="pastille baisse">{{ signe(-alerte.ecart_pct) }} ailleurs</span>
</template>
