<!--
  Le marché français famille par famille, en bas de Mes prix (ticket #21).

  Repris de contenuVueMarche() de la démo des CMO : d'abord les 5 familles
  qui bougent le plus (2 % ou plus sur 3 mois), puis toutes sur demande.
  Ce sont des tendances (indices INSEE), pas des prix au kilo.
-->

<script setup>
import { computed } from 'vue'
import LogoProduit from '../LogoProduit.vue'
import { etat } from '../../etat.js'
import { eur, signe } from '../../outils/formats.js'

const props = defineProps({
  // Le marché : { lignes, sources }
  marche: { type: Object, default: null },
})

// Flèche devant l'évolution selon la tendance
const FLECHE = { hausse: '↗ ', baisse: '↘ ', stable: '' }

const lignes = computed(() => (props.marche && props.marche.lignes) || [])
// Les 5 familles qui bougent le plus (2 % ou plus, en hausse ou en baisse)
const fortes = computed(() =>
  lignes.value
    .filter((l) => Math.abs(Number(l.evolution_3_mois) || 0) >= 2)
    .sort((a, b) => Math.abs(b.evolution_3_mois) - Math.abs(a.evolution_3_mois))
    .slice(0, 5),
)
const toutes = computed(() => etat.toutMarche || !fortes.value.length)
const montrees = computed(() => (toutes.value ? lignes.value : fortes.value))

/** Ligne « 1 an : +3,2 % » sous le nom de la famille. */
function sousTitre(l) {
  return '1 an : ' + (l.evolution_1_an !== null && l.evolution_1_an !== undefined ? signe(l.evolution_1_an) : '-')
}

/** Prix au kilo quand il existe : « 2,10 €/kg (prix moyen en Espagne) ». */
function sousPrix(l) {
  return l.prix_kg ? eur(l.prix_kg) + '/kg (' + String(l.prix_libelle).replace('espagne', 'Espagne') + ')' : null
}
</script>

<template>
  <div v-if="!lignes.length" class="carte vide">Données du marché français indisponibles pour le moment.</div>
  <template v-else>
    <div class="section-bloc">
      <div class="section-tete">
        <h2>{{ toutes ? 'Toutes les familles (' + lignes.length + ')' : 'Ce qui bouge le plus' }}</h2>
        <span class="compteur">{{ lignes[0].mois }}</span>
      </div>
      <div class="carte liste">
        <div v-for="l in montrees" :key="l.libelle" class="rang statique marche">
          <span class="tuile creme" aria-hidden="true"><LogoProduit :nom="l.libelle" /></span>
          <span class="rang-corps">
            <span class="rang-titre" style="font-size: 16px">{{ l.libelle }}</span>
            <span class="rang-sous">{{ sousTitre(l) }}</span>
            <span v-if="sousPrix(l)" class="rang-sous">{{ sousPrix(l) }}</span>
          </span>
          <span class="rang-cote">
            <span class="pastille" :class="l.tendance === 'hausse' ? 'hausse' : l.tendance === 'baisse' ? 'baisse' : 'neutre'">{{ l.evolution_3_mois === null ? '-' : FLECHE[l.tendance || 'stable'] + signe(l.evolution_3_mois) }}</span>
            <span class="rang-sous">sur 3 mois</span>
          </span>
        </div>
      </div>
    </div>
    <button v-if="montrees.length < lignes.length" type="button" class="btn btn-plein" @click="etat.toutMarche = true">Voir les {{ lignes.length }} familles de produits</button>
    <p class="note-bas">Sources : {{ marche.sources }}. Ce sont des tendances : il n'existe pas de prix public au kilo pour la plupart des produits vendus aux pros.</p>
  </template>
</template>
