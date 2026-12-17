<!--
  Boutons « Négocier » et « Changer de fournisseur » sous un produit, dans
  les listes « À décider » et « Mes prix » (ticket #49).

  Repris de actionsDirectes() de la démo des CMO (commit a592699 du
  17/12/2026). Un seul geste : le bouton ouvre l'écran Décision, qui
  enregistre le choix dès son arrivée (voir etat.directe et Decision.vue).
  Un choix déjà fait est marqué d'une coche et ouvre la décision prise.
  Rien n'est jamais envoyé au fournisseur ni commandé.
-->

<script setup>
import { useRouter } from 'vue-router'
import Icone from './Icone.vue'
import { etat } from '../etat.js'
import { ICONE_CHANGER, ICONE_NEGO, ICONE_OK } from '../outils/icones.js'

const props = defineProps({
  // { alerte, id, choix } : l'alerte du produit, et le choix déjà fait ou null (voir suiviDuProduit)
  suivi: { type: Object, required: true },
  // Écran où revient le bouton Retour de la Décision : « #/ » ou « #/prix »
  origine: { type: String, required: true },
})
const router = useRouter()

const BOUTONS = [
  { choix: 'Négocier', cle: 'negocier', icone: ICONE_NEGO, couleur: '#4A3800' },
  { choix: 'Changer de fournisseur', cle: 'changer', icone: ICONE_CHANGER, couleur: '#141418' },
]

/** Ouvre la Décision ; le choix part à l'arrivée, sauf s'il est déjà fait. */
function agir(choix) {
  const { id, choix: dejaFait } = props.suivi
  etat.origineRetour = props.origine
  if (dejaFait === choix) {
    router.push('/decision/' + id)
    return
  }
  etat.directe = { id: String(id), choix }
  router.push('/decision/' + id + (dejaFait ? '/changer' : ''))
}
</script>

<template>
  <div class="rang-actions" role="group" :aria-label="'Agir sur ' + suivi.alerte.produit">
    <button
      v-for="b in BOUTONS"
      :key="b.cle"
      type="button"
      class="btn-mini"
      :class="{ fait: suivi.choix === b.choix }"
      :data-direct="b.cle"
      :aria-label="b.choix + (suivi.choix === b.choix ? ' (déjà choisi)' : '') + ' : ' + suivi.alerte.produit"
      @click="agir(b.choix)"
    >
      <Icone v-if="suivi.choix === b.choix" :d="ICONE_OK" :taille="16" couleur="#0F6B46" :epaisseur="2.8" />
      <Icone v-else :d="b.icone" :taille="16" :couleur="b.couleur" :epaisseur="2" />
      <span>{{ b.choix }}</span>
    </button>
  </div>
</template>
