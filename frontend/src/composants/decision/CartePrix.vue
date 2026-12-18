<!--
  Carte du prix de l'écran Décision : le nouveau prix, la hausse, ce qu'elle
  coûte par mois, et la comparaison avec le fournisseur le moins cher
  (ticket #21).

  Repris de la « carte principale » de ecranDecision() dans la démo des CMO.
-->

<script setup>
import { computed } from 'vue'
import Icone from '../Icone.vue'
import { FLECHE_HAUT } from '../../outils/icones.js'
import { court, ecartEnEuros, eur0, moisDe, nb, prixU, signe, unite } from '../../outils/formats.js'

const props = defineProps({
  // L'alerte affichée
  alerte: { type: Object, required: true },
  // Vrai pour montrer les deux fournisseurs côte à côte (seulement avant de décider)
  comparatif: { type: Boolean, default: false },
})

const u = computed(() => unite(props.alerte.unite))
// Une hausse qui coûte quelque chose chaque mois
const hausse = computed(() => Number(props.alerte.variation_pct) > 0 && Number(props.alerte.impact_mensuel) > 0)
// Le prix monte ou baisse, même si l'on ne sait pas encore ce que ça pèse par mois (#49)
const variation = computed(() => Number(props.alerte.variation_pct) || 0)
// L'écart en euros, à côté du % : « · +1,10 €/kg »
const enEuros = computed(() => {
  const e = ecartEnEuros(props.alerte)
  return e ? ' · ' + e : ''
})
// Un autre fournisseur vend moins cher
const ailleurs = computed(() => !!props.alerte.fournisseur_moins_cher && Number(props.alerte.ecart_pct) > 0)
</script>

<template>
  <section class="carte carte-interne" aria-label="Prix actuel et comparatif">
    <div style="display: flex; flex-direction: column; gap: 4px">
      <div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px 12px">
        <p class="prix-geant">{{ nb(Number(alerte.nouveau_prix).toFixed(2)) + '\u00A0€' }}<small>/{{ u }}</small></p>
        <span v-if="variation > 0" class="pastille hausse" style="font-size: 15px; padding: 6px 12px"><Icone :d="FLECHE_HAUT" :taille="15" couleur="#B51B4C" :epaisseur="2.6" />+{{ nb(alerte.variation_pct) + '\u00A0%' + enEuros }}</span>
        <span v-else-if="variation < 0" class="pastille baisse">{{ signe(variation) + enEuros }}</span>
        <span v-else class="pastille neutre">Prix stable</span>
      </div>
      <span v-if="variation !== 0 && alerte.ancien_prix !== null && alerte.ancien_prix !== undefined" class="rang-sous">{{ nb(Number(alerte.ancien_prix).toFixed(2)) + '\u00A0€/' + u + ' ' + moisDe(alerte.date_ancien_prix) }}</span>
    </div>

    <!-- Ce que coûte la hausse sur les achats du mois -->
    <div v-if="hausse" class="separe" style="display: flex; flex-direction: column; gap: 2px">
      <span class="impact-chiffre hausse">+{{ eur0(alerte.impact_mensuel) }} par mois</span>
      <span class="rang-sous">Sur vos {{ nb(Math.round(alerte.quantite_30j * 10) / 10) + '\u00A0' + u }} achetés en 30 jours</span>
    </div>
    <!-- Ou ce qu'on peut gagner ailleurs, quand le prix n'a pas bougé -->
    <div v-else-if="ailleurs" class="separe" style="display: flex; flex-direction: column; gap: 2px">
      <span class="impact-chiffre baisse">{{ Number(alerte.economie_mensuelle) > 0 ? eur0(alerte.economie_mensuelle) + ' à gagner par mois' : signe(alerte.ecart_pct) + " plus cher qu'ailleurs" }}</span>
      <span class="rang-sous">Votre prix n'a pas bougé, mais {{ court(alerte.fournisseur_moins_cher) }} est {{ nb(alerte.ecart_pct) + '\u00A0%' }} moins cher.</span>
    </div>

    <!-- Les deux fournisseurs côte à côte, le moins cher en premier -->
    <div v-if="ailleurs && comparatif" class="comparatif-bloc">
      <div class="comparatif-ligne meilleur">
        <span class="comparatif-gauche">
          <span style="font-weight: 700">{{ alerte.fournisseur_moins_cher }}</span>
          <span class="pastille baisse">Le moins cher</span>
        </span>
        <span class="comparatif-prix" style="color: var(--pistache)">{{ prixU(alerte.prix_moins_cher, alerte.unite) }}</span>
      </div>
      <div class="comparatif-ligne">
        <span class="comparatif-gauche">
          <span style="font-weight: 600">{{ alerte.fournisseur }}</span>
          <span class="pastille encre">Vous</span>
        </span>
        <span class="comparatif-prix">{{ prixU(alerte.nouveau_prix, alerte.unite) }}</span>
      </div>
    </div>
  </section>
</template>
