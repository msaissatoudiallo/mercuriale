<!--
  Liste « À valider » d'Aujourd'hui : les documents lus par l'IA qui attendent
  la vérification du boulanger (ticket #21).

  Repris de blocAValider() de la démo des CMO. Chaque document a une pastille
  d'état, par ordre de gravité : Suspect (rouge), En attente, Photo floue ou
  « n à vérifier » (ambre), sinon Lisible (pistache).
-->

<script setup>
import Icone from '../Icone.vue'
import { CHEVRON, ICONE_BOUCLIER, ICONE_DOC } from '../../outils/icones.js'
import { dateCourte, estSuspect } from '../../outils/formats.js'

defineProps({
  // Les documents à valider (donnees.a_valider)
  documents: { type: Array, required: true },
})

/** Vrai si la photo n'est pas nette (floue ou partielle). */
function floue(v) {
  return !!v.qualite_image && v.qualite_image !== 'nette'
}

/** Vrai si le document demande une attention (photo floue ou lignes en doute) : couleur ambre. */
function aVerifier(v) {
  return floue(v) || !!v.nb_doutes
}
</script>

<template>
  <section id="sec-valider" class="section-bloc" aria-label="À valider">
    <div class="section-tete">
      <h2>À valider</h2>
      <span class="compteur">{{ documents.length }} document{{ documents.length > 1 ? 's' : '' }}</span>
    </div>
    <p class="section-note">{{ documents.length > 1 ? "Les plus anciens d'abord, avant le calcul des hausses." : 'Vérifiez ce que Mercuriale a lu.' }}</p>
    <div class="carte liste">
      <a
        v-for="v in documents"
        :key="v.id"
        class="rang"
        :class="{ 'etat-danger': estSuspect(v), 'etat-ambre': !estSuspect(v) && aVerifier(v) }"
        :href="'#/valider/' + v.id"
      >
        <span
          class="tuile"
          :class="estSuspect(v) ? 'danger' : aVerifier(v) ? 'ambre' : 'pistache'"
          aria-hidden="true"
        >
          <Icone :d="estSuspect(v) ? ICONE_BOUCLIER : ICONE_DOC" :taille="20" :couleur="estSuspect(v) ? '#FFFFFF' : '#141418'" />
        </span>
        <span class="rang-corps">
          <span class="rang-ligne1">
            <span class="rang-titre">{{ v.fournisseur || 'Fournisseur inconnu' }}</span>
            <span v-if="estSuspect(v)" class="pastille danger"><Icone :d="ICONE_BOUCLIER" :taille="13" couleur="#FFFFFF" :epaisseur="2.3" />Suspect</span>
            <span v-else-if="v.attendre" class="pastille neutre">En attente</span>
            <span v-else-if="floue(v)" class="pastille ambre">Photo floue</span>
            <span v-else-if="v.nb_doutes" class="pastille ambre">{{ v.nb_doutes }} à vérifier</span>
            <span v-else class="pastille baisse">Lisible</span>
          </span>
          <span class="rang-ligne2">
            <!-- La date et le nombre de lignes d'abord ; le numéro en dernier : il passe
                 entier à la ligne si la place manque, jamais coupé (choix de la démo) -->
            <span class="rang-sous meta-doc">
              <span class="meta-doc-in">
                <span>{{ (v.type_document === 'facture' ? 'Facture' : 'Tarif') + (v.date_document ? ' du ' + dateCourte(v.date_document) : '') + ' ' }}</span>
                <span>{{ v.nb_lignes + ' ligne' + (v.nb_lignes > 1 ? 's' : '') + ' ' }}</span>
                <span v-if="v.numero_document">{{ 'n° ' + v.numero_document }}</span>
              </span>
            </span>
            <span v-if="v.source === 'email'" class="badge-inline">reçu par e-mail</span>
          </span>
        </span>
        <Icone :d="CHEVRON" :taille="17" couleur="#666570" :epaisseur="2.3" />
      </a>
    </div>
  </section>
</template>
