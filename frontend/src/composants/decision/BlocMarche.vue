<!--
  Bloc « Marché français » de l'écran Décision : la hausse du fournisseur
  comparée à l'évolution des prix en France (indices INSEE) (ticket #21).

  Repris de blocMarcheDecision() et puceMarche() de la démo des CMO :
    - deux cases : la hausse chez le fournisseur, l'évolution du marché sur
      une durée comparable ;
    - une phrase de verdict : la hausse suit-elle le marché, ou est-ce un
      argument pour négocier (écart d'au moins 3 points) ?
    - un détail repliable : prix « au rythme du marché », évolutions à 1 mois,
      3 mois, 1 an, matière première, sources.
  Toutes les phrases sont écrites par le code à partir des chiffres, pas par
  l'IA : elles ne peuvent pas inventer un chiffre.
-->

<script setup>
import { computed } from 'vue'
import Icone from '../Icone.vue'
import { etat } from '../../etat.js'
import { CHEVRON_BAS } from '../../outils/icones.js'
import { court, ecartEnEuros, eur, moisDe, prixU, signe } from '../../outils/formats.js'

const props = defineProps({
  // L'alerte, avec marche_france (indice INSEE) et marche_au_rythme (comparaison sur la même durée)
  alerte: { type: Object, required: true },
  // Vrai si le prix du fournisseur a augmenté
  hausse: { type: Boolean, default: false },
})

const m = computed(() => props.alerte.marche_france)
const r = computed(() => props.alerte.marche_au_rythme)
// L'évolution du marché sur la durée la plus comparable connue (3 mois à défaut)
const evo = computed(() => (r.value ? Number(r.value.evolution_marche) : Number(m.value.evolution_3_mois)))
const periode = computed(() => {
  if (!r.value) return 'sur 3 mois'
  return r.value.mois_compares === 1 ? 'sur le dernier mois connu' : 'sur les ' + r.value.mois_compares + ' derniers mois connus'
})
// Écart d'au moins 3 points avec le marché : la hausse n'est pas expliquée par le marché
const ecartFort = computed(() => !!r.value && Number(r.value.ecart_points) >= 3)

// Le prix du fournisseur a baissé, et l'écart en euros sous le % (#49)
const baisse = computed(() => Number(props.alerte.variation_pct) < 0)
const enEuros = computed(() => ecartEnEuros(props.alerte))

/** Couleur d'une évolution : framboise si +1 % ou plus, pistache si -1 % ou moins, neutre sinon. */
function couleur(n) {
  return n >= 1 ? 'color:var(--framboise)' : n <= -1 ? 'color:var(--pistache)' : ''
}

// Le verdict, en une à trois phrases
const verdict = computed(() => {
  const a = props.alerte
  const phrases = []
  if (props.hausse && ecartFort.value) phrases.push('Sur une durée comparable, le marché a bougé de ' + signe(evo.value) + ', ' + court(a.fournisseur) + ' de ' + signe(a.variation_pct) + ". L'écart n'est pas expliqué par le marché : c'est un argument pour négocier.")
  else if (props.hausse) phrases.push('Cette hausse suit à peu près le marché (' + signe(evo.value) + ' ' + periode.value + ').')
  else if (baisse.value) phrases.push('Votre prix a baissé de ' + signe(a.variation_pct).replace('−', '') + '. Le marché est à ' + signe(evo.value) + ' ' + periode.value + '.')
  else phrases.push('Votre prix est stable. Le marché est à ' + signe(evo.value) + ' ' + periode.value + '.')
  // La matière première annonce souvent les hausses à venir
  const am = m.value.amont
  if (am && Number(am.evolution_3_mois) >= 5) phrases.push('Attention : le ' + am.indice.toLowerCase() + ' a pris ' + signe(am.evolution_3_mois) + ' en 3 mois (' + signe(am.evolution_1_an) + ' sur un an). Le prix ' + m.value.de + " suit en général avec quelques mois de retard : d'autres hausses sont probables.")
  else if (am && Number(am.evolution_1_an) <= -5) phrases.push('Côté matière première, le ' + am.indice.toLowerCase() + ' est à ' + signe(am.evolution_1_an) + ' sur un an : rien ne pousse le prix ' + m.value.de + ' vers le haut.')
  // Indice plus large que le produit (ensemble de l'alimentaire, levure et sel...) : on le dit (#64)
  if (m.value.approximatif) phrases.push("Pas d'indice précis pour ce produit : la comparaison se fait avec l'indice le plus proche (" + m.value.indice.toLowerCase() + ').')
  return phrases.join(' ')
})

// Détail « au rythme du marché » : ce que coûterait le produit s'il avait suivi l'indice
const cher = computed(() => !!r.value && Number(r.value.ecart_kg) >= 0.01)
const texteEcart = computed(() => {
  if (cher.value && ecartFort.value) return prixU(r.value.ecart_kg, props.alerte.unite) + ' de plus que le marché'
  if (cher.value) return prixU(r.value.ecart_kg, props.alerte.unite) + ' au-dessus, dans la marge du marché'
  return 'Dans le prix du marché'
})
const couleurEcart = computed(() => (cher.value && ecartFort.value ? 'color:var(--framboise)' : cher.value ? 'color:var(--texte-sec)' : 'color:var(--pistache)'))

// Les trois puces d'évolution (une puce sans valeur n'est pas affichée)
const puces = computed(() => [
  ['1 mois', m.value.evolution_1_mois],
  ['3 mois', m.value.evolution_3_mois],
  ['1 an', m.value.evolution_1_an],
].filter(([, v]) => v !== null && v !== undefined))

const source = computed(() => {
  const a = props.alerte
  return (r.value ? 'Prix « au rythme du marché » : votre ancien prix (' + prixU(a.ancien_prix, a.unite) + ' ' + moisDe(a.date_ancien_prix) + ") × l'évolution de l'indice. " : '') + 'Source : ' + m.value.source + '. Publié avec un à deux mois de retard.'
})

// Le détail reste ouvert ou fermé d'un affichage à l'autre (comme la démo)
const cleDetail = computed(() => 'marche-' + props.alerte.id)
</script>

<template>
  <section v-if="m" class="carte carte-interne" aria-label="Marché français">
    <div class="marche-tete">
      <b>{{ 'MARCHÉ FRANÇAIS · ' + m.indice.toUpperCase() }}</b>
      <span>{{ 'INSEE · ' + m.mois }}</span>
    </div>
    <div class="marche-duo">
      <div class="marche-case" :class="{ hausse }">
        <span class="chiffre" :style="hausse ? 'color:var(--framboise)' : baisse ? 'color:var(--pistache)' : ''">{{ hausse || baisse ? signe(alerte.variation_pct) : 'stable' }}</span>
        <span v-if="(hausse || baisse) && enEuros" class="chiffre-euros">{{ enEuros }}</span>
        <span class="legende">{{ 'chez ' + court(alerte.fournisseur) + (alerte.date_ancien_prix ? ', depuis ' + moisDe(alerte.date_ancien_prix) : '') }}</span>
      </div>
      <div class="marche-case" :class="{ hausse: evo >= 1, baisse: evo <= -1 }">
        <span class="chiffre" :style="couleur(evo)">{{ signe(evo) }}</span>
        <span class="legende">le marché, {{ periode }}</span>
        <!-- Pas le prix du marché : le prix du boulanger s'il avait suivi le marché (#58) -->
        <span v-if="r && Number(r.prix_kg) > 0" class="legende">À ce rythme, vous paieriez <b style="white-space: nowrap">{{ '≈ ' + prixU(r.prix_kg, alerte.unite) }}</b></span>
      </div>
    </div>
    <p class="marche-verdict">{{ verdict }}</p>

    <details class="accord-detail" :open="etat.detailsOuverts[cleDetail] || null" @toggle="etat.detailsOuverts[cleDetail] = $event.currentTarget.open">
      <summary>
        <span>Détail INSEE, prix au rythme du marché et sources</span>
        <span class="accord-chevron" aria-hidden="true"><Icone :d="CHEVRON_BAS" :taille="18" couleur="#5C5B66" /></span>
      </summary>
      <div class="accord-contenu">
        <div v-if="r && Number(r.prix_kg) > 0" class="marche-prix">
          <div class="marche-prix-ligne">
            <span><span class="rang-sous">Au rythme du marché</span><b>{{ '≈ ' + prixU(r.prix_kg, alerte.unite) }}</b></span>
            <span style="text-align: right"><span class="rang-sous">Facturé</span><b>{{ prixU(alerte.nouveau_prix, alerte.unite) }}</b></span>
          </div>
          <span class="marche-ecart" :style="couleurEcart">{{ texteEcart }}</span>
        </div>
        <div class="puces-marche">
          <span v-for="[lib, v] in puces" :key="lib" class="puce-marche"><span>{{ lib }}</span><b :style="couleur(Number(v))">{{ signe(Number(v)) }}</b></span>
        </div>
        <div v-if="m.amont" class="marche-info">
          <span>{{ 'Matière première · ' + m.amont.indice }}</span>
          <b>{{ signe(m.amont.evolution_3_mois) + ' (3 mois) · ' + signe(m.amont.evolution_1_an) + ' (1 an)' }}</b>
        </div>
        <div v-if="m.cours" class="marche-info">
          <span>{{ m.cours.libelle }}</span>
          <b>{{ eur(m.cours.prix_kg) + '/kg' }}</b>
        </div>
        <div v-if="m.prix_kg" class="marche-info">
          <span>Prix moyen en magasin en France</span>
          <b>{{ eur(m.prix_kg) + '/kg' }}</b>
        </div>
        <p class="marche-source">{{ source }}</p>
      </div>
    </details>
  </section>
</template>
