<!--
  Logo en couleur d'un produit de boulangerie (ticket #21).

  Même dessin que la fonction logoProduit() de la démo des CMO : une forme
  pleine colorée, un détail éventuel, puis les traits à l'encre. Pour une
  farine, un sac teinté selon la céréale avec le numéro du type (45, 65...),
  sinon un petit épi. Le choix du logo est fait par choisirLogo()
  (src/outils/logos.js).
-->

<script setup>
import { computed } from 'vue'
import { choisirLogo, EPI_DU_SAC } from '../outils/logos.js'

const props = defineProps({
  // Nom du produit tel qu'il est affiché (« Beurre de tourage 82 % »...)
  nom: { type: String, default: '' },
  // Taille en pixels, 30 comme dans la démo
  taille: { type: [Number, String], default: 30 },
})

// Couleur de l'encre des traits, la même que dans la démo
const ENCRE = '#141418'

// Logo choisi pour ce nom : recalculé seulement si le nom change
const logo = computed(() => choisirLogo(props.nom))

/**
 * Identifiant lisible du logo, recopié de la démo (data-logo) : utile pour
 * vérifier dans le navigateur quel dessin a été choisi.
 */
const identifiant = computed(() => {
  const { cle, numero, teinte } = logo.value
  return cle + (numero ? '-' + numero : '') + (teinte ? '-' + teinte.slice(1) : '')
})
</script>

<template>
  <svg
    :width="taille"
    :height="taille"
    viewBox="0 0 24 24"
    fill="none"
    :stroke="ENCRE"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    class="logo-produit"
    :data-logo="identifiant"
  >
    <!-- 1. La forme pleine, dans la teinte de la céréale pour une farine -->
    <path v-if="logo.dessin[0]" :d="logo.dessin[0]" :fill="logo.teinte || logo.dessin[1]" />
    <!-- 2. Le détail plein (bouchon, jaune d'œuf...), trait un peu plus fin -->
    <path v-if="logo.dessin[3]" :d="logo.dessin[3]" :fill="logo.dessin[4]" stroke-width="1.5" />
    <!-- 3. Les traits à l'encre, par-dessus -->
    <path v-if="logo.dessin[2]" :d="logo.dessin[2]" />
    <!-- 4. Sur un sac de farine : le numéro du type, ou un petit épi s'il n'y en a pas -->
    <text
      v-if="logo.cle === 'sacFarine' && logo.numero"
      x="12"
      :y="logo.numero.length > 2 ? 16.4 : 17.2"
      text-anchor="middle"
      :font-size="logo.numero.length > 2 ? 7.2 : 9.6"
      font-weight="800"
      :fill="ENCRE"
      stroke="none"
      style="font-family: var(--font-titre); letter-spacing: -0.04em"
    >{{ logo.numero }}</text>
    <path v-else-if="logo.cle === 'sacFarine'" :d="EPI_DU_SAC" :fill="ENCRE" stroke-width="0.7" />
  </svg>
</template>
