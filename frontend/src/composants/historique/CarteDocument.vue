<!--
  Une facture ou un devis validé, dans l'Historique (ticket #67).
  Fermée : fournisseur, numéro, date et total. Ouverte : ce qui a été lu et
  enregistré, ligne par ligne. La photo n'est pas gardée après validation
  (choix de confidentialité) : on montre donc les lignes, pas l'image.
-->
<script setup>
import { computed } from 'vue'
import Icone from '../Icone.vue'
import { court, dateFr, eur, prixU } from '../../outils/formats.js'
import { CHEVRON_BAS } from '../../outils/icones.js'

const props = defineProps({
  // Le document : { fournisseur, numero_document, date_document, valide_le, total_ht, lignes }
  doc: { type: Object, required: true },
})

const facture = computed(() => props.doc.type_document === 'facture')
const titre = computed(() => (facture.value ? 'Facture' : 'Tarif') + (props.doc.numero_document ? ' n° ' + props.doc.numero_document : ''))
const nbLignes = computed(() => props.doc.lignes.length + (props.doc.lignes.length > 1 ? ' produits' : ' produit'))

/** Le détail d'une ligne : « 30 × 18,60 € = 558,00 € » pour une facture, le prix au kilo sinon. */
function detail(l) {
  const parts = []
  if (facture.value && l.quantite && l.prix_unitaire_ht) parts.push(l.quantite + ' × ' + eur(l.prix_unitaire_ht) + (l.montant_ht ? ' = ' + eur(l.montant_ht) : ''))
  if (l.prix_par_unite_base) parts.push(prixU(l.prix_par_unite_base, l.unite_base))
  return parts.join(' · ')
}
</script>

<template>
  <details class="carte doc-histo">
    <summary class="rang">
      <span class="rang-corps">
        <span class="rang-ligne1">
          <span class="rang-titre" style="font-size: 16px">{{ court(doc.fournisseur) }}</span>
          <b v-if="doc.total_ht">{{ eur(doc.total_ht) }} HT</b>
        </span>
        <span class="rang-sous">{{ titre + ' · ' + dateFr(doc.date_document) }}</span>
        <span class="rang-sous">{{ nbLignes + (doc.valide_le ? ' · validé le ' + dateFr(doc.valide_le) : '') }}</span>
      </span>
      <span class="accord-chevron" aria-hidden="true"><Icone :d="CHEVRON_BAS" :taille="18" couleur="#5C5B66" /></span>
    </summary>
    <ul class="doc-histo-lignes">
      <li v-for="(l, i) in doc.lignes" :key="i">
        <span class="rang-titre" style="font-size: 15px">{{ l.produit }}</span>
        <span class="rang-sous">{{ detail(l) }}</span>
        <span v-if="l.doute && l.motif_doute" class="rang-sous">À vérifier : {{ l.motif_doute }}</span>
      </li>
    </ul>
  </details>
</template>
