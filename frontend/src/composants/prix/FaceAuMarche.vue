<!--
  « Vous » face au « Marché » pour un produit de Mes prix (ticket #21).

  Repris de faceAuMarche() de la démo des CMO : l'évolution du prix chez le
  fournisseur depuis la facture d'avant, à côté de l'évolution du marché
  français sur 3 mois (INSEE), puis un verdict en une phrase.
  Sous les %, les écarts en euros (par kilo, et par mois si l'alerte l'a
  chiffré) et le marché sur 1 mois : ajouts des CMO du 17/12 (ticket #49).
  Le verdict est écrit par le code à partir des deux chiffres, jamais par l'IA.
-->

<script setup>
import { computed } from 'vue'
import { ecartSigne, eur0, nb, signe } from '../../outils/formats.js'

const props = defineProps({
  // La ligne de prix (variation_pct, marche_france)
  prix: { type: Object, required: true },
  // L'alerte de ce produit, ouverte ou décidée, pour les montants en euros
  alerte: { type: Object, default: null },
})

// Évolution chez le fournisseur (null pour un premier prix)
const v = computed(() => (props.prix.variation_pct === null || props.prix.variation_pct === undefined ? null : Number(props.prix.variation_pct)))
// Évolution du marché sur 3 mois (null si inconnue)
const m = computed(() => {
  const mf = props.prix.marche_france
  return mf && mf.evolution_3_mois !== null && mf.evolution_3_mois !== undefined ? Number(mf.evolution_3_mois) : null
})

// Évolution du marché sur 1 mois (null si inconnue)
const m1 = computed(() => {
  const mf = props.prix.marche_france
  return mf && mf.evolution_1_mois !== null && mf.evolution_1_mois !== undefined ? Number(mf.evolution_1_mois) : null
})

// L'alerte porte-t-elle bien sur le prix affiché ? Sinon ses montants ne s'appliquent pas
const memePrix = computed(() => {
  const a = props.alerte
  return !!a && a.ancien_prix !== null && a.ancien_prix !== undefined && Math.abs(Number(a.nouveau_prix) - Number(props.prix.prix)) < 0.005
})
// Écart en euros avec le prix d'avant : celui de l'alerte, sinon retrouvé depuis le %
const ecart = computed(() => {
  if (!v.value) return null
  const prix = Number(props.prix.prix)
  const avant = memePrix.value ? Number(props.alerte.ancien_prix) : prix / (1 + v.value / 100)
  return ecartSigne(prix - avant, props.prix.unite)
})
// Ce que la hausse pèse par mois, seulement si l'alerte l'a chiffré
const parMois = computed(() => (memePrix.value && v.value > 0 && Number(props.alerte.impact_mensuel) > 0 ? '+' + eur0(props.alerte.impact_mensuel) + '/mois' : null))

// Verdict : un écart de 2 points ou plus avec le marché compte (seuil de la démo)
const verdict = computed(() => {
  if (v.value === null || m.value === null) return null
  let res
  if (v.value > 0 && v.value - m.value >= 2) res = { ton: 'hausse', texte: 'Votre prix monte plus vite que le marché' }
  else if (v.value > 0) res = { ton: 'neutre', texte: 'Votre prix monte comme le marché' }
  else if (v.value < 0) res = { ton: 'baisse', texte: 'Votre prix a baissé' }
  else if (m.value <= -2) res = { ton: 'ambre', texte: 'Le marché baisse, pas votre prix' }
  else if (m.value >= 2) res = { ton: 'baisse', texte: 'Stable chez vous alors que le marché monte' }
  else res = { ton: 'neutre', texte: 'Stable, comme le marché' }
  if (props.prix.marche_france.approximatif) res.texte += ' (indice alimentaire général)'
  return res
})

const texteVous = computed(() => (v.value === null ? '1er prix' : v.value > 0 ? '↗ +' + nb(v.value) + ' %' : v.value < 0 ? '↘ ' + signe(v.value) : 'stable'))
// « - » quand le marché est inconnu (la démo mettait un tiret long)
const texteMarche = computed(() => (m.value === null ? '-' : (m.value >= 2 ? '↗ ' : m.value <= -2 ? '↘ ' : '') + signe(m.value)))
</script>

<template>
  <span class="rang-comparaison">
    <span class="face-a-face">
      <span class="face vous" :class="{ hausse: v > 0, baisse: v < 0 }">
        <span class="face-nom">Vous</span>
        <span class="face-val">{{ texteVous }}</span>
        <span v-if="ecart" class="face-sous">{{ ecart }}</span>
        <span v-if="parMois" class="face-sous">{{ parMois }}</span>
      </span>
      <span class="face marche">
        <span class="face-nom">Marché</span>
        <span class="face-val">{{ texteMarche }}</span>
        <span v-if="m !== null" class="face-sous">sur 3 mois</span>
        <span v-if="m1 !== null" class="face-sous">1 mois <b>{{ signe(m1) }}</b></span>
      </span>
    </span>
    <span v-if="verdict" class="verdict" :class="verdict.ton">{{ verdict.texte }}</span>
  </span>
</template>
