<!--
  Écran « Scanner » : le boulanger envoie une facture ou un devis à
  Mercuriale (ticket #21).

  Repris de ecranScanner() de la démo des CMO (mini-app/index.html,
  lignes 5131 à 5220), avec un changement décidé au call CMO du 16/12 :
  deux entrées séparées, « Facture » et « Devis », choisies en haut de
  l'écran. La démo devinait le type d'après le nom du fichier ; ici c'est le
  boulanger qui le dit. Si l'agent de lecture (ticket #18) lit un autre type,
  l'écran propose de le corriger en un clic, sans rejeter le document (#49).

  Les étapes de l'écran :
    1. départ : le viseur (ouvre l'appareil photo) et « Importer » ;
    2. contrôle : le document en grand, « Envoyer à Mercuriale » ;
    3. envoyé : les étapes de la lecture (BlocEnvoye) ;
    ou envoi groupé si plusieurs fichiers sont choisis (BlocLot).

  Pas d'élément enveloppe : chaque bloc est un enfant direct de <main id="ecran">.
-->

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import BandeauDanger from '../composants/BandeauDanger.vue'
import Icone from '../composants/Icone.vue'
import Segments from '../composants/Segments.vue'
import BlocEnvoye from '../composants/scanner/BlocEnvoye.vue'
import BlocLot from '../composants/scanner/BlocLot.vue'
import DessinFacture from '../composants/scanner/DessinFacture.vue'
import { autreDocument, choisirFichier, choisirFichiers, envoyerDocument } from '../actions.js'
import { etat } from '../etat.js'
import { nb } from '../outils/formats.js'
import { ICONE_IMPORT, ICONE_OK, ICONE_PHOTO } from '../outils/icones.js'

const s = computed(() => etat.scan)
const f = computed(() => s.value.fichier)
// Étape de contrôle : un fichier choisi, pas encore envoyé (ou en cours d'envoi)
const enApercu = computed(() => (s.value.statut === 'pret' || s.value.statut === 'envoi') && !!f.value)
const estImage = computed(() => enApercu.value && !!s.value.apercu)
const envoi = computed(() => s.value.statut === 'envoi')

// Les deux entrées du Scanner
const TYPES = [
  { valeur: 'facture', libelle: 'Facture' },
  { valeur: 'devis', libelle: 'Devis' },
]

// Titre et sous-titre selon l'étape (mêmes textes que la démo)
const titre = computed(() => (enApercu.value ? (estImage.value ? "C'est lisible ?" : 'Prêt à envoyer') : 'Scanner'))
const sousTitre = computed(() => {
  if (enApercu.value) return estImage.value ? 'Entier, net, sans reflet : envoyez.' : 'Mercuriale lit toutes les pages du PDF.'
  if (s.value.statut === 'envoye') return null
  return s.value.type === 'devis' ? 'Devis ou tarif reçu d\'un fournisseur.' : 'Facture ou ticket fournisseur.'
})

// Taille du fichier, lisible : « 1,4 Mo » ou « 320 Ko »
const taille = computed(() => {
  const o = f.value.size
  return o > 1048576 ? nb((o / 1048576).toFixed(1)) + ' Mo' : Math.max(1, Math.round(o / 1024)) + ' Ko'
})

// Champs de fichier cachés : le viseur ouvre l'appareil photo, « Importer » le sélecteur
const entreePhoto = ref(null)
const entreeImport = ref(null)

/** Photo prise : un seul fichier. */
function auChoixPhoto(e) {
  choisirFichier(e.target.files[0], 'photo')
  e.target.value = '' // pour pouvoir reprendre la même photo
}

/** Fichiers importés : un ou plusieurs. */
function auChoixImport(e) {
  choisirFichiers(e.target.files)
  e.target.value = ''
}

/** « Reprendre » (photo) ou « Changer » (fichier) : retour au départ ; on rouvre l'appareil photo si c'était une photo. */
function reprendre() {
  const photo = s.value.origine === 'photo'
  autreDocument()
  if (photo) entreePhoto.value?.click()
}

// Fichiers déposés sur la page ou choisis dans la barre latérale (voir App.vue)
watch(
  () => etat.fichiersDeposes,
  (liste) => {
    if (!liste || !liste.length) return
    etat.fichiersDeposes = null
    choisirFichiers(liste)
  },
  { immediate: true },
)

// En quittant l'écran, le résultat déjà vu ne rejoue plus son animation
onBeforeUnmount(() => {
  if (s.value.suivi) s.value.suivi.anime = false
})
</script>

<template>
  <div class="entete-page-texte">
    <h1>{{ titre }}</h1>
    <span v-if="sousTitre" class="sous-titre">{{ sousTitre }}</span>
  </div>

  <div class="grille-col scanner-col">
    <!-- Envoyé : ce qui se passe maintenant, puis on enchaîne -->
    <BlocEnvoye v-if="s.statut === 'envoye'" />

    <template v-else>
      <input ref="entreePhoto" type="file" accept="image/*" capture="environment" class="cache" tabindex="-1" aria-hidden="true" @change="auChoixPhoto" />
      <input ref="entreeImport" type="file" accept="image/*,application/pdf" multiple class="cache" tabindex="-1" aria-hidden="true" @change="auChoixImport" />

      <BandeauDanger v-if="s.erreur" titre="Envoi refusé" :message="s.erreur" />

      <!-- Plusieurs fichiers : envoi groupé -->
      <BlocLot v-if="s.statut === 'lot'" />

      <template v-else>
        <!-- Deux entrées : facture ou devis (décision du call CMO).
             Cachées une fois le fichier choisi (#49) : sinon on croit que le même
             document est à la fois dans Facture et dans Devis. Le type choisi reste
             écrit sous l'aperçu, et « Changer » ramène aux deux entrées. -->
        <Segments v-if="!enApercu" v-model="etat.scan.type" :options="TYPES" etiquette="Type de document" />

        <!-- Départ : le viseur (toute la carte ouvre l'appareil photo), puis l'import -->
        <template v-if="!enApercu">
          <button type="button" class="viseur" @click="entreePhoto.click()">
            <span class="viseur-scene" aria-hidden="true">
              <DessinFacture />
              <span class="viseur-balayage"></span>
              <span class="viseur-coin hg"></span><span class="viseur-coin hd"></span>
              <span class="viseur-coin bg"></span><span class="viseur-coin bd"></span>
            </span>
            <span class="viseur-action"><Icone :d="ICONE_PHOTO" :taille="22" couleur="#141418" />Prendre en photo</span>
          </button>
          <button type="button" class="btn btn-plein" @click="entreeImport.click()"><Icone :d="ICONE_IMPORT" :taille="20" couleur="#141418" />Importer une photo ou un PDF</button>
          <ul class="scan-astuces" aria-label="Pour une bonne photo">
            <li v-for="t in ['Bien à plat', 'Sans reflet', 'Entière dans le cadre']" :key="t"><Icone :d="ICONE_OK" :taille="14" couleur="#0F6B46" :epaisseur="2.8" />{{ t }}</li>
          </ul>
          <div class="zone-depot" aria-hidden="true">Sur ordinateur : glissez ici un ou plusieurs fichiers (photo ou PDF)</div>
        </template>

        <!-- Contrôle : le document en grand, puis une seule rangée d'actions -->
        <template v-else>
          <figure class="scan-apercu" :class="{ pdf: !estImage, envoi }">
            <img v-if="estImage" :src="s.apercu" alt="Aperçu du document à envoyer" />
            <span v-else class="pdf-badge" aria-hidden="true">PDF</span>
            <span v-if="envoi" class="viseur-balayage" aria-hidden="true"></span>
            <figcaption>
              <span class="scan-apercu-nom">{{ f.name || 'Photo' }}</span>
              <span class="scan-apercu-poids">{{ taille + ' · ' + (s.type === 'devis' ? 'devis' : 'facture') }}</span>
            </figcaption>
          </figure>
          <div class="scan-actions">
            <button type="button" class="btn" :disabled="envoi" :aria-label="s.origine === 'photo' ? 'Reprendre la photo' : 'Changer de document'" @click="reprendre">{{ s.origine === 'photo' ? 'Reprendre' : 'Changer' }}</button>
            <button type="button" class="btn btn-principal" :aria-disabled="envoi || null" :aria-busy="envoi || null" @click="envoyerDocument">{{ envoi ? 'Envoi en cours…' : 'Envoyer à Mercuriale' }}</button>
          </div>
        </template>
      </template>
    </template>
  </div>
</template>
