<!--
  Une ligne lue par l'IA sur un document, dans l'écran Valider (ticket #21).

  Repris de rangLigne() dans ecranValider() de la démo des CMO :
    - le produit et son prix au kilo (ou « À compléter », « Ignorée », ou le
      prix corrigé en vert) ;
    - le libellé exact et le calcul lus sur le papier (quantité × prix =
      montant), pour comparer avec le document ;
    - le motif du doute en ambre (ou en rouge si la ligne est suspecte) ;
    - le bouton Corriger (un simple crayon si la ligne est lue sans souci).
-->

<script setup>
import { computed } from 'vue'
import Icone from '../Icone.vue'
import { etat } from '../../etat.js'
import { prixApresCorrection } from '../../outils/corrections.js'
import { eur, nb, sansOrphelin, unite } from '../../outils/formats.js'
import { ICONE_EDITER } from '../../outils/icones.js'

const props = defineProps({
  // Identifiant du document
  docId: { type: [String, Number], required: true },
  // La ligne lue
  ligne: { type: Object, required: true },
})

const l = computed(() => props.ligne)
// La correction du boulanger sur cette ligne, s'il y en a une
const c = computed(() => (etat.corrections[props.docId] || {})[l.value.i])
const ignoree = computed(() => !!(c.value && c.value.ignorer))
const apres = computed(() => prixApresCorrection(l.value, c.value))
const prixManquant = computed(() => l.value.prix_par_unite_base === null || l.value.prix_par_unite_base === undefined)
// Une ligne « suspecte » est en rouge, un simple doute en ambre
const suspecte = computed(() => !!l.value.doute && /suspect/i.test(String(l.value.motif_doute || '')))
const enDoute = computed(() => !!l.value.doute && !ignoree.value)

const prixAffiche = computed(() => {
  if (ignoree.value) return 'Ignorée'
  if (apres.value) return nb(apres.value.prix.toFixed(2)) + '\u00A0€/' + unite(apres.value.unite)
  if (!prixManquant.value) return nb(Number(l.value.prix_par_unite_base).toFixed(2)) + '\u00A0€/' + unite(l.value.unite_base)
  return 'À compléter'
})
const couleurPrix = computed(() => {
  if (ignoree.value) return 'color:var(--texte-meta)'
  if (apres.value) return 'color:var(--pistache)'
  if (suspecte.value) return ''
  return l.value.doute ? 'color:var(--ambre)' : ''
})

// Le calcul lu sur le document : « 3 × 9,40 € = 28,20 € »
const calcul = computed(() => {
  const x = l.value
  let texte = x.quantite !== null && x.prix_unitaire_ht !== null && x.quantite !== undefined
    ? nb(x.quantite) + ' × ' + eur(x.prix_unitaire_ht)
    : x.prix_unitaire_ht !== null && x.prix_unitaire_ht !== undefined ? eur(x.prix_unitaire_ht) : ''
  if (x.montant_ht !== null && x.montant_ht !== undefined) texte += (texte ? ' = ' : '') + eur(x.montant_ht)
  return texte
})

// Bouton Corriger : vert si déjà corrigé, ambre si c'est la correction attendue
const classeBouton = computed(() => {
  if (c.value) return 'btn-corriger modifie'
  const prioritaire = l.value.doute && (prixManquant.value || /montant|quantité|contenance/i.test(String(l.value.motif_doute || '')))
  return 'btn-corriger' + (prioritaire ? ' prioritaire' : '')
})
const libelleBouton = computed(() => (ignoree.value ? 'Ignorée · Modifier' : apres.value ? 'Corrigé · Modifier' : prixManquant.value ? 'Compléter' : 'Corriger'))
// Ligne lue sans problème et pas encore corrigée : un simple crayon suffit
const crayonSeul = computed(() => !l.value.doute && !c.value)

/** Ouvre la feuille de correction de cette ligne. */
function corriger() {
  etat.sheet = { type: 'correction', docId: props.docId, ligne: l.value }
}
</script>

<template>
  <div class="rang statique" :class="{ 'ligne-ignoree': ignoree, 'etat-danger': !ignoree && suspecte, 'etat-ambre': !ignoree && !suspecte && ligne.doute }" style="align-items: flex-start">
    <div class="rang-corps">
      <div class="rang-ligne1">
        <span class="rang-titre">{{ sansOrphelin(ligne.produit) }}</span>
        <span class="rang-valeur" :style="couleurPrix">{{ prixAffiche }}</span>
      </div>
      <!-- En doute : le détail lu passe sous le titre, le motif à côté du bouton -->
      <span v-if="enDoute" class="rang-mono">
        <span class="rang-mono-lib">{{ ligne.libelle_exact || '' }}</span>
        <span v-if="calcul" class="rang-mono-calc">{{ calcul }}</span>
      </span>
      <div class="ligne-pied-actions" :class="{ 'en-ligne': !enDoute }">
        <span v-if="enDoute" class="pastille" :class="suspecte ? 'danger' : 'ambre'" style="white-space: normal">À vérifier : {{ ligne.motif_doute || '' }}</span>
        <span v-else class="rang-mono">
          <span class="rang-mono-lib">{{ ligne.libelle_exact || '' }}</span>
          <span v-if="calcul" class="rang-mono-calc">{{ calcul }}</span>
        </span>
        <button type="button" :class="[classeBouton, { 'icone-seule': crayonSeul }]" :aria-label="libelleBouton + ' : ' + ligne.produit" :title="crayonSeul ? 'Corriger' : null" @click="corriger">
          <Icone :d="ICONE_EDITER" :taille="crayonSeul ? 17 : 14" /><template v-if="!crayonSeul">{{ libelleBouton }}</template>
        </button>
      </div>
    </div>
  </div>
</template>
