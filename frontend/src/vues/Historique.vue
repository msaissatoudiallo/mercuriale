<!--
  Écran « Historique » : toutes les décisions du boulanger, de la plus
  récente à la plus ancienne, regroupées par mois (ticket #21).

  Repris de ecranHistorique() de la démo des CMO (mini-app/index.html,
  lignes 4685 à 4757) :
    - un résumé en pastilles (« 3 décisions », « 1 à négocier »...) ;
    - un bloc par mois ; chaque décision rouvre l'écran Décision, pour la
      revoir ou changer d'avis (le retour ramène ici).
  Cet écran a été ajouté par les CMO après le découpage des tickets : il
  n'est pas listé dans le #21, mais fait partie de la démo à reproduire.
  Onglets Factures et Devis (#67, retour du test d'Audrey) : les documents
  validés, avec ce qui a été lu, rangés par mois comme les décisions.

  Pas d'élément enveloppe : chaque bloc est un enfant direct de <main id="ecran">.
-->

<script setup>
import { computed } from 'vue'
import BandeauDanger from '../composants/BandeauDanger.vue'
import BoutonActualiser from '../composants/BoutonActualiser.vue'
import Icone from '../composants/Icone.vue'
import LogoProduit from '../composants/LogoProduit.vue'
import Segments from '../composants/Segments.vue'
import Squelettes from '../composants/Squelettes.vue'
import CarteDocument from '../composants/historique/CarteDocument.vue'
import { charger, etat } from '../etat.js'
import { court, dateFr, prixU, sansOrphelin, signe } from '../outils/formats.js'
import { CHEVRON } from '../outils/icones.js'

const d = computed(() => etat.donnees)

// Les onglets (#67) : les décisions, puis ce qui a été chargé
const ONGLETS = [
  { valeur: 'decisions', libelle: 'Décisions' },
  { valeur: 'factures', libelle: 'Factures' },
  { valeur: 'devis', libelle: 'Devis' },
]
const SOUS_TITRES = {
  decisions: 'Vos décisions, de la plus récente à la plus ancienne.',
  factures: 'Vos factures validées et ce qui a été lu, les plus récentes en haut.',
  devis: 'Vos tarifs et devis validés, les plus récents en haut.',
}
const VIDES = {
  factures: 'Aucune facture validée pour l\'instant. Scannez ou importez une facture : après validation, elle s\'affichera ici.',
  devis: 'Aucun devis validé pour l\'instant. Les tarifs de vos fournisseurs s\'afficheront ici après validation.',
}
// Les documents de l'onglet ouvert (factures ou devis)
const documents = computed(() => ((d.value && d.value.historique) || {})[etat.ongletHistorique] || [])
const docsParMois = computed(() => parMoisDe(documents.value, 'date_document'))

// Libellé court, couleur et compte au pluriel de chaque choix (mêmes que la démo)
const CHOIX = {
  'Garder': { court: 'Gardé', ton: 'neutre', pluriel: (n) => n + (n > 1 ? ' gardés' : ' gardé') },
  'Négocier': { court: 'À négocier', ton: 'ambre', pluriel: (n) => n + ' à négocier' },
  'Changer de fournisseur': { court: 'Changement', ton: 'myrtille', pluriel: (n) => n + (n > 1 ? ' changements' : ' changement') },
}

// Les décisions, la plus récente d'abord (dates au format AAAA-MM-JJ : l'ordre du texte est celui des dates)
const decisions = computed(() => ((d.value && d.value.decisions) || []).slice().sort((a, b) => String(b.date).localeCompare(String(a.date))))

// Combien de décisions de chaque choix, pour le résumé
const resume = computed(() => {
  const comptes = {}
  decisions.value.forEach((x) => {
    comptes[x.choix] = (comptes[x.choix] || 0) + 1
  })
  return Object.keys(CHOIX).filter((c) => comptes[c]).map((c) => ({ ton: CHOIX[c].ton, texte: CHOIX[c].pluriel(comptes[c]) }))
})

/**
 * Un bloc par mois, dans l'ordre de la liste : [{ cle: '2026-12', titre: 'Décembre 2026', elements }].
 * Sert aux décisions (champ « date ») et aux documents (« date_document »).
 */
function parMoisDe(liste, champ) {
  const blocs = []
  const index = {}
  liste.forEach((x) => {
    const cle = String(x[champ] || '').slice(0, 7)
    if (!index[cle]) {
      let titre = cle
      const quand = new Date(Number(cle.slice(0, 4)), Number(cle.slice(5, 7)) - 1, 1)
      if (!isNaN(quand)) {
        titre = quand.toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' })
        titre = titre.charAt(0).toUpperCase() + titre.slice(1)
      }
      index[cle] = { cle, titre, elements: [] }
      blocs.push(index[cle])
    }
    index[cle].elements.push(x)
  })
  return blocs
}
const parMois = computed(() => parMoisDe(decisions.value, 'date'))

/** Le choix d'une décision : libellé court et couleur (le choix brut s'il est inconnu). */
function choix(x) {
  return CHOIX[x.choix] || { court: x.choix, ton: 'neutre' }
}

/** L'évolution du prix qui a mené à la décision : « 8,20 €/kg → 9,30 €/kg (+13,4 %) ». */
function evolution(x) {
  const a = x.alerte
  if (!a || !a.ancien_prix || !a.nouveau_prix) return null
  return prixU(a.ancien_prix, a.unite) + ' → ' + prixU(a.nouveau_prix, a.unite) + (a.variation_pct ? ' (' + signe(a.variation_pct) + ')' : '')
}
</script>

<template>
  <div class="entete-page">
    <div class="entete-page-texte">
      <h1>Historique</h1>
      <span class="sous-titre">{{ SOUS_TITRES[etat.ongletHistorique] }}</span>
    </div>
    <BoutonActualiser v-if="!etat.mobile" />
  </div>

  <template v-if="etat.erreur && !d">
    <BandeauDanger titre="Connexion impossible" :message="etat.erreur" />
    <button type="button" class="btn btn-principal" @click="charger()">Réessayer</button>
  </template>

  <Squelettes v-else-if="!d" :nombre="4" />

  <template v-else>
    <Segments v-model="etat.ongletHistorique" :options="ONGLETS" etiquette="Que voulez-vous revoir ?" />
  </template>

  <!-- Onglets Factures et Devis (#67) -->
  <template v-if="d && etat.ongletHistorique !== 'decisions'">
    <div v-if="!documents.length" class="carte vide">{{ VIDES[etat.ongletHistorique] }}</div>
    <section v-for="m in docsParMois" :key="m.cle" class="section-bloc" :aria-label="'Documents de ' + m.titre.toLowerCase()">
      <div class="section-tete">
        <h2>{{ m.titre }}</h2>
        <span class="compteur">{{ m.elements.length }}</span>
      </div>
      <CarteDocument v-for="doc in m.elements" :key="doc.id" :doc="doc" />
    </section>
    <!-- Rappel légal (#78) : Mercuriale ne garde pas les photos, le boulanger garde ses factures 10 ans (L123-22) -->
    <p v-if="documents.length" class="note-bas">Touchez un document pour voir ce qui a été lu. Mercuriale garde les prix, pas les factures : conservez vos originaux 10 ans (obligation légale).</p>
  </template>

  <div v-else-if="d && !decisions.length" class="carte vide">Aucune décision pour l'instant. Quand un prix monte, Mercuriale vous demande quoi faire : vos choix s'afficheront ici.</div>

  <template v-else-if="d">
    <div class="histo-resume" role="group" aria-label="Résumé de vos décisions">
      <span class="pastille encre">{{ decisions.length + (decisions.length > 1 ? ' décisions' : ' décision') }}</span>
      <span v-for="r in resume" :key="r.texte" class="pastille" :class="r.ton">{{ r.texte }}</span>
    </div>

    <section v-for="m in parMois" :key="m.cle" class="section-bloc" :aria-label="'Décisions de ' + m.titre.toLowerCase()">
      <div class="section-tete">
        <h2>{{ m.titre }}</h2>
        <span class="compteur">{{ m.elements.length }}</span>
      </div>
      <div class="carte liste">
        <!-- Une décision dont l'alerte est connue se rouvre ; sinon simple ligne -->
        <component
          :is="x.alerte ? 'a' : 'div'"
          v-for="x in m.elements"
          :key="x.decision_id || x.alerte_id"
          :class="x.alerte ? 'rang haut' : 'rang statique haut'"
          :href="x.alerte ? '#/decision/' + x.alerte_id : null"
          @click="x.alerte && (etat.origineRetour = '#/historique')"
        >
          <span class="tuile creme" aria-hidden="true"><LogoProduit :nom="x.produit" /></span>
          <span class="rang-corps">
            <span class="rang-ligne1">
              <span class="rang-titre" style="font-size: 16px">{{ sansOrphelin(x.produit) }}</span>
              <span class="pastille" :class="choix(x).ton">{{ choix(x).court }}</span>
            </span>
            <span class="rang-sous">{{ court(x.fournisseur) + ' · ' + dateFr(x.date) }}</span>
            <span v-if="evolution(x)" class="rang-sous">{{ evolution(x) }}</span>
          </span>
          <Icone v-if="x.alerte" :d="CHEVRON" :taille="17" couleur="#666570" :epaisseur="2.3" />
          <span v-else class="rang-place" aria-hidden="true"></span>
        </component>
      </div>
    </section>
    <p class="note-bas">Touchez une décision pour la revoir ou changer d'avis.</p>
  </template>
</template>
