<!--
  Feuille de correction d'une ligne lue, sur l'écran Valider (ticket #21).

  Repris de afficherSheet() de la démo des CMO. Le boulanger peut :
    - choisir un format courant (sac de 25 kg, brique de 1 L...) ou taper
      une contenance ;
    - corriger le montant HT imprimé ;
    - ignorer la ligne (livraison, consigne).
  Le nouveau prix s'affiche en direct (« → 3,13 €/L »). Rien n'est envoyé
  ici : la correction est gardée, puis envoyée avec « Valider la lecture ».

  Choix : on travaille sur un brouillon ; « Appliquer » le garde,
  « Réinitialiser » efface la correction, fermer la feuille l'abandonne.
-->

<script setup>
import { computed, reactive } from 'vue'
import FeuilleBas from '../FeuilleBas.vue'
import Icone from '../Icone.vue'
import { annoncer, cloner, etat } from '../../etat.js'
import { FORMATS, prixApresCorrection } from '../../outils/corrections.js'
import { nb, sansOrphelin, unite } from '../../outils/formats.js'
import { ICONE_FERMER } from '../../outils/icones.js'

const props = defineProps({
  // Identifiant du document
  docId: { type: [String, Number], required: true },
  // La ligne lue à corriger (i = son numéro dans le document)
  ligne: { type: Object, required: true },
})

const emit = defineEmits(['fermer'])

// Brouillon : copie de la correction déjà faite, ou vide
const dejaFaite = (etat.corrections[props.docId] || {})[props.ligne.i]
const b = reactive(dejaFaite ? cloner(dejaFaite) : {})

/** Un format courant choisi en un clic. */
function choisirFormat(f) {
  delete b.ignorer
  b.contenance = f[1]
  b.unite = f[2]
}

/** Vrai si ce format est celui du brouillon (la puce apparaît enfoncée). */
function formatActif(f) {
  return f[2] === 'piece' ? b.unite === 'piece' : Number(b.contenance) === f[1] && b.unite === f[2]
}

/** Contenance tapée à la main : l'unité passe en kg si aucune n'est choisie. */
function saisirContenance(e) {
  b.contenance = e.target.value
  if (!b.unite || b.unite === 'piece') b.unite = 'kg'
}

// Valeurs affichées dans les champs (avec la virgule française)
const contenanceAffichee = computed(() => (b.unite !== 'piece' && b.contenance ? String(b.contenance).replace('.', ',') : ''))
const montantAffiche = computed(() => (b.montant_ht !== undefined ? String(b.montant_ht).replace('.', ',') : ''))
const indiceMontant = computed(() => (props.ligne.montant_ht !== null && props.ligne.montant_ht !== undefined ? nb(props.ligne.montant_ht) : '0,00'))

// Doute sur le montant (quantité × prix ≠ montant) : on demande d'abord le
// montant imprimé, le format ensuite (choix de la démo)
const montantDabord = computed(() => {
  const motif = String(props.ligne.motif_doute || '')
  return !!props.ligne.doute && /montant/i.test(motif) && !/contenance/i.test(motif)
})

// Le prix recalculé, montré en direct
const apercu = computed(() => {
  const apres = prixApresCorrection(props.ligne, b)
  return apres ? '→ ' + nb(apres.prix.toFixed(2)) + '\u00A0€/' + unite(apres.unite) + ' (recalculé à la validation)' : ''
})

/** « L'ignorer » : la ligne ne sera pas enregistrée. */
function ignorer() {
  for (const cle of Object.keys(b)) delete b[cle]
  b.ignorer = true
}

/** « Réinitialiser » : la correction de cette ligne est effacée. */
function reinitialiser() {
  const toutes = etat.corrections[props.docId]
  if (toutes) delete toutes[props.ligne.i]
  emit('fermer')
}

/** « Appliquer » : la correction est gardée (une correction vide est retirée). */
function appliquer() {
  const toutes = (etat.corrections[props.docId] = etat.corrections[props.docId] || {})
  const vide = !b.ignorer && !b.unite && (b.montant_ht === undefined || b.montant_ht === '')
  if (vide) delete toutes[props.ligne.i]
  else toutes[props.ligne.i] = cloner(b)
  emit('fermer')
  annoncer('Correction enregistrée pour ' + props.ligne.produit)
}
</script>

<template>
  <FeuilleBas @fermer="emit('fermer')">
    <div class="sheet-tete">
      <div style="min-width: 0">
        <h2 id="sheet-titre">{{ sansOrphelin(ligne.produit) }}</h2>
        <div class="rang-mono" style="margin-top: 2px">{{ ligne.libelle_exact || '' }}</div>
      </div>
      <button type="button" class="bouton-rond" aria-label="Fermer" @click="emit('fermer')">
        <Icone :d="ICONE_FERMER" :taille="20" couleur="#141418" />
      </button>
    </div>

    <div v-if="ligne.doute && ligne.motif_doute" class="pastille ambre" style="align-self: flex-start; white-space: normal">À vérifier : {{ ligne.motif_doute }}</div>

    <!-- Ligne ignorée -->
    <template v-if="b.ignorer">
      <div class="encadre-info">
        <span class="encadre-info-titre">LIGNE IGNORÉE</span>
        <p class="encadre-info-msg">Cette ligne ne sera pas enregistrée lors de la validation.</p>
      </div>
      <button type="button" class="btn btn-compact" @click="delete b.ignorer">Rétablir cette ligne</button>
    </template>

    <template v-else>
      <!-- Les deux blocs dans un même conteneur : l'ordre change selon le doute -->
      <div style="display: flex; flex-direction: column; gap: 14px">
        <div :style="{ display: 'flex', flexDirection: 'column', gap: '8px', order: montantDabord ? 2 : 1 }" :class="{ 'bloc-second': montantDabord }">
          <span style="font-size: 14px; font-weight: 700; color: var(--texte-sec)">Combien contient une unité ?</span>
          <div class="puces-choix" role="group" aria-label="Formats courants">
            <button v-for="f in FORMATS" :key="f[0]" type="button" class="puce-choix" :aria-pressed="formatActif(f) ? 'true' : 'false'" @click="choisirFormat(f)">{{ f[0] }}</button>
          </div>
          <div class="saisie-ligne">
            <label for="sheet-cont" style="font-size: 15px; color: var(--texte-sec)">Autre :</label>
            <input id="sheet-cont" type="text" inputmode="decimal" placeholder="5" :value="contenanceAffichee" @input="saisirContenance" />
            <select aria-label="Unité" :value="b.unite && b.unite !== 'piece' ? b.unite : 'kg'" @change="b.unite = $event.target.value">
              <option v-for="u in ['kg', 'g', 'L', 'cL', 'mL']" :key="u" :value="u">{{ u }}</option>
            </select>
          </div>
        </div>
        <div class="saisie-ligne" :style="{ order: montantDabord ? 1 : 2 }" :class="{ 'bloc-second': !montantDabord }">
          <label for="sheet-mt" style="font-size: 15px; font-weight: 600; color: var(--texte)">Montant HT imprimé :</label>
          <span class="saisie-groupe">
            <input id="sheet-mt" type="text" inputmode="decimal" :placeholder="indiceMontant" :value="montantAffiche" @input="b.montant_ht = $event.target.value.replace(',', '.')" />
            <span style="font-weight: 700">€</span>
          </span>
        </div>
      </div>

      <div v-if="apercu" id="sheet-preview" class="nouveau-prix-preview">{{ apercu }}</div>

      <button type="button" class="btn-texte gauche sec" @click="ignorer">Ce n'est pas un produit (livraison, consigne…) : l'ignorer</button>
    </template>

    <div class="pied-ligne-egal" style="padding-top: 4px">
      <button type="button" class="btn" @click="reinitialiser">Réinitialiser</button>
      <button type="button" class="btn btn-principal" @click="appliquer">Appliquer</button>
    </div>
  </FeuilleBas>
</template>

<style scoped>
/* Le second bloc est séparé du premier par un trait (comme dans la démo) */
.bloc-second {
  border-top: 1px solid var(--trait);
  padding-top: 12px;
}
</style>
