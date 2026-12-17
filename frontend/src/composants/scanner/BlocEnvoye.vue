<!--
  Après l'envoi d'un document : les étapes de sa lecture, dans l'état où
  elles sont vraiment (ticket #21).

  Repris de blocScanEnvoye() de la démo des CMO, pour les cas qui existent
  dans notre version :
    - « C'est envoyé » : reçu, Mercuriale le lit (en cours) ;
    - « C'est lu » : lu, à vous de valider (bouton « Vérifier la lecture ») ;
    - « C'est traité » : lu, puis validé ou refusé depuis ;
    - « Pas le bon type » (nouveau) : envoyé comme facture alors que c'est
      un devis, ou l'inverse ; rien n'est enregistré, on propose de le
      renvoyer dans le bon tunnel (décision du call CMO : deux entrées).
  « anime » : le résultat vient d'arriver, seules les étapes qui changent
  se posent (classes n-... du CSS de la démo).
-->

<script setup>
import { computed } from 'vue'
import Icone from '../Icone.vue'
import { autreDocument, renvoyerAutreType } from '../../actions.js'
import { etat } from '../../etat.js'
import { estSuspect, libelleTypeDoc } from '../../outils/formats.js'
import { ICONE_BOUCLIER, ICONE_FERMER, ICONE_INFO, ICONE_OK, ICONE_PHOTO } from '../../outils/icones.js'

const s = computed(() => etat.scan)
const r = computed(() => (s.value.suivi ? s.value.suivi.resultat : null))
const anime = computed(() => !!s.value.suivi && s.value.suivi.anime)
// Une lecture validée ou refusée depuis n'est plus dans « À valider »
const docActuel = computed(() => {
  if (!r.value || r.value.genre !== 'valider') return null
  return ((etat.donnees && etat.donnees.a_valider) || []).find((v) => String(v.id) === String(r.value.id)) || null
})
const situation = computed(() => {
  if (!r.value) return 'en-cours'
  if (r.value.genre === 'valider') return docActuel.value ? 'a-valider' : 'traite'
  return r.value.genre
})

// Tuiles de couleur du titre (mêmes que la démo)
const VERT = { fond: 'var(--pistache-vif)', dessin: ICONE_OK, couleur: '#141418', trait: 2.6 }
const GRIS = { fond: 'var(--surface-alt)', dessin: ICONE_INFO, couleur: '#141418', trait: 2 }
const tuile = computed(() => (situation.value === 'mauvais-type' ? GRIS : VERT))
const titre = computed(() => ({ 'en-cours': "C'est envoyé.", 'a-valider': "C'est lu.", traite: "C'est lu.", 'mauvais-type': 'Pas le bon type.' })[situation.value])

/**
 * Résumé du document lu : « Facture Grossiste Leduc, 2 lignes, dont 1 à
 * vérifier. » Repris de suiviResumeDoc() de la démo.
 */
function resumeDoc(v) {
  if (!v) return 'Document lu.'
  let texte = libelleTypeDoc(v.type_document) + (v.fournisseur ? ' ' + v.fournisseur : '')
  if (v.nb_lignes) texte += ', ' + v.nb_lignes + ' ligne' + (v.nb_lignes > 1 ? 's' : '')
  if (v.nb_doutes) texte += ', dont ' + v.nb_doutes + ' à vérifier'
  texte += '.'
  if (!estSuspect(v) && v.qualite_image && v.qualite_image !== 'nette') texte += ' Photo floue : vérifiez bien.'
  return texte
}

// Les étapes : { classe, titre, detail, message (détail en grand), change (ce qui se pose), suspect }
const etapes = computed(() => {
  const recu = { classe: 'fait', titre: 'Document reçu' }
  if (situation.value === 'a-valider') {
    const d = docActuel.value
    return [recu,
      { classe: 'fait', titre: "Mercuriale l'a lu", detail: resumeDoc(d), change: 'point titre detail', suspect: estSuspect(d) },
      { classe: 'en-cours pose', titre: 'À vous de valider', detail: 'Vérifiez la lecture : les hausses se calculent ensuite.', change: 'point detail apres' }]
  }
  if (situation.value === 'traite') {
    return [recu,
      { classe: 'fait', titre: "Mercuriale l'a lu", detail: resumeDoc(r.value.doc) },
      { classe: 'fait', titre: "C'est traité", detail: "Ce document n'est plus à valider." }]
  }
  if (situation.value === 'mauvais-type') {
    return [recu,
      { classe: 'fait', titre: "Mercuriale l'a lu", change: 'point titre' },
      { classe: 'neutre', titre: 'Pas enregistré', detail: r.value.message, message: true, change: 'point titre detail apres' }]
  }
  return [recu,
    { classe: 'en-cours', titre: 'Mercuriale le lit', detail: 'En cours : quelques secondes, parfois une minute.' },
    { classe: '', titre: 'À vous de valider', detail: "Dès que c'est lu, vous pourrez vérifier ici. Les hausses se calculent ensuite." }]
})

/** Classes d'une étape : son état, plus ce qui « se pose » si le résultat vient d'arriver. */
function classesEtape(e) {
  const mouvement = anime.value && e.change ? e.change.split(' ').map((c) => ' n-' + c).join('') : ''
  return e.classe + mouvement
}

/** Petit dessin dans le point de l'étape : coche, croix ou tiret. */
function marque(e) {
  if (/(^| )fait( |$)/.test(e.classe)) return { d: ICONE_OK, taille: 12, trait: 3.2 }
  if (/(^| )echec( |$)/.test(e.classe)) return { d: ICONE_FERMER, taille: 11, trait: 3.4 }
  if (/(^| )neutre( |$)/.test(e.classe)) return { d: 'M7 12h10', taille: 12, trait: 3.2 }
  return null
}

// Il y a un résultat à montrer (le titre se pose)
const resultat = computed(() => !!r.value && situation.value !== 'traite')
</script>

<template>
  <section
    class="carte carte-interne scan-suite"
    :class="{ 'n-titre': anime && resultat, 'n-tuile': anime && resultat && tuile !== VERT }"
    aria-label="Document envoyé"
    :data-suivi="situation"
  >
    <div class="resultat-tete">
      <span class="resultat-tuile" :style="{ background: tuile.fond }" aria-hidden="true"><Icone :d="tuile.dessin" :taille="26" :couleur="tuile.couleur" :epaisseur="tuile.trait" /></span>
      <h2 style="font-size: 22px">{{ titre }}</h2>
    </div>
    <ol class="scan-etapes">
      <li v-for="e in etapes" :key="e.titre" :class="classesEtape(e)" :aria-current="/(^| )en-cours( |$)/.test(e.classe) ? 'step' : null">
        <span class="scan-etape-point" aria-hidden="true"><Icone v-if="marque(e)" :d="marque(e).d" :taille="marque(e).taille" couleur="#FFFFFF" :epaisseur="marque(e).trait" /></span>
        <span class="scan-etape-titre">{{ e.titre }}</span>
        <span v-if="e.detail" class="scan-etape-detail" :class="{ message: e.message }">{{ e.detail }}</span>
        <span v-if="e.suspect" class="pastille danger"><Icone :d="ICONE_BOUCLIER" :taille="13" couleur="#FFFFFF" :epaisseur="2.3" />Suspect : regardez-le de près</span>
      </li>
    </ol>
  </section>

  <template v-if="situation === 'a-valider'">
    <a class="btn btn-principal btn-plein" :class="{ vient: anime }" :href="'#/valider/' + r.id" @click="etat.origineRetour = '#/'">Vérifier la lecture</a>
    <button type="button" class="btn btn-plein" @click="autreDocument"><Icone :d="ICONE_PHOTO" :taille="20" couleur="#141418" />Scanner un autre document</button>
  </template>
  <template v-else-if="situation === 'mauvais-type'">
    <button type="button" class="btn btn-principal btn-plein" @click="renvoyerAutreType">Renvoyer comme {{ s.type === 'facture' ? 'devis' : 'facture' }}</button>
    <button type="button" class="btn btn-plein" @click="autreDocument"><Icone :d="ICONE_PHOTO" :taille="20" couleur="#141418" />Scanner un autre document</button>
  </template>
  <template v-else>
    <button type="button" class="btn btn-principal btn-plein" @click="autreDocument"><Icone :d="ICONE_PHOTO" :taille="20" couleur="#141418" />Scanner un autre document</button>
    <a class="btn btn-plein" href="#/">Retour à Aujourd'hui</a>
  </template>
</template>
