<!--
  Écran « Mes prix » : les prix d'achat du boulanger au kilo ou au litre,
  face au marché français (ticket #21).

  Repris de ecranPrix() de la démo des CMO (mini-app/index.html, lignes
  4590 à 4683) :
    - filtres Tout / En hausse / Stables, et une recherche quand la liste
      dépasse 12 produits ;
    - pour chaque produit : prix, fournisseur, « Vous » face au « Marché »,
      et « Moins cher : ... » si un autre fournisseur fait mieux (comparaison
      avec les devis et tarifs reçus) ;
    - un produit en alerte ouvre l'écran Décision ; « Négocier » et « Changer
      de fournisseur » décident en un geste (ticket #49) ;
    - en bas, tout le marché français sur demande.

  Pas d'élément enveloppe : chaque bloc est un enfant direct de <main id="ecran">.
-->

<script setup>
import { computed } from 'vue'
import ActionsDirectes from '../composants/ActionsDirectes.vue'
import BandeauDanger from '../composants/BandeauDanger.vue'
import BoutonActualiser from '../composants/BoutonActualiser.vue'
import Icone from '../composants/Icone.vue'
import LogoProduit from '../composants/LogoProduit.vue'
import Segments from '../composants/Segments.vue'
import Squelettes from '../composants/Squelettes.vue'
import FaceAuMarche from '../composants/prix/FaceAuMarche.vue'
import VueMarche from '../composants/prix/VueMarche.vue'
import { charger, etat } from '../etat.js'
import { court, dateCourte, eur, prixU, sansOrphelin, suiviDuProduit } from '../outils/formats.js'
import { CHEVRON, ICONE_CHERCHER } from '../outils/icones.js'

const d = computed(() => etat.donnees)
const tousLesPrix = computed(() => (d.value && d.value.prix) || [])

const FILTRES = [
  { valeur: 'tout', libelle: 'Tout' },
  { valeur: 'hausse', libelle: 'En hausse' },
  { valeur: 'stable', libelle: 'Stables' },
]
// Au-delà de 12 produits : recherche, et liste coupée avec « Voir les N produits »
const LIMITE = 12

/** Texte sans accents ni majuscules, pour que « creme » trouve « Crème ». */
function simplifier(t) {
  return String(t).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
}

// Les produits qui passent le filtre et la recherche
const filtres = computed(() => {
  const q = simplifier(etat.recherchePrix.trim())
  return tousLesPrix.value.filter((p) => {
    const hausse = Number(p.variation_pct) > 0
    if (etat.filtre === 'hausse' && !hausse) return false
    if (etat.filtre === 'stable' && hausse) return false
    if (q && !simplifier(p.produit + ' ' + p.fournisseur).includes(q)) return false
    return true
  })
})
// Liste coupée à 12 tant qu'on n'a pas demandé à tout voir (pas coupée pour un seul produit de plus)
const lignes = computed(() => {
  const coupee = etat.filtre === 'tout' && !etat.recherchePrix.trim() && !etat.toutVoir && filtres.value.length > LIMITE + 1
  return coupee ? filtres.value.slice(0, LIMITE) : filtres.value
})

/** L'alerte ouverte sur ce produit, s'il y en a une : la ligne ouvre alors la Décision. */
function alerteDe(p) {
  return ((d.value && d.value.a_decider) || []).find((a) => a.produit === p.produit) || null
}

/** L'alerte du produit, ouverte ou déjà décidée : pour les boutons et les écarts en euros (#49). */
function suiviDe(p) {
  return d.value ? suiviDuProduit(d.value, p.produit) : null
}

// Message quand la liste est vide
const texteVide = computed(() => {
  if (etat.recherchePrix.trim()) return 'Aucun produit ne correspond à « ' + etat.recherchePrix + ' ».'
  if (etat.filtre === 'hausse') return 'Aucune hausse en ce moment.'
  return "Aucun prix pour l'instant. Scannez une facture."
})

const marche = computed(() => (d.value && d.value.marche) || null)
const aMarche = computed(() => !!marche.value && !!marche.value.lignes && marche.value.lignes.length > 0)

/** « Voir tout le marché français » : toutes les familles, sur le même écran. */
function voirFamilles() {
  etat.voirFamilles = true
  etat.toutMarche = true
}
</script>

<template>
  <div class="entete-page">
    <div class="entete-page-texte">
      <h1>Mes prix</h1>
      <span class="sous-titre">Vos prix au kilo ou au litre, face au marché français.</span>
    </div>
    <BoutonActualiser v-if="!etat.mobile" />
  </div>

  <template v-if="etat.erreur && !d">
    <BandeauDanger titre="Connexion impossible" :message="etat.erreur" />
    <button type="button" class="btn btn-principal" @click="charger()">Réessayer</button>
  </template>

  <Squelettes v-else-if="!d" :nombre="4" />

  <template v-else>
    <Segments v-model="etat.filtre" :options="FILTRES" etiquette="Filtrer les produits" />

    <!-- La recherche n'apparaît que quand la liste devient longue -->
    <div v-if="tousLesPrix.length > LIMITE" class="champ champ-recherche">
      <Icone :d="ICONE_CHERCHER" :taille="18" couleur="#666570" />
      <label for="champ-recherche-prix" class="sr">Chercher un produit ou un fournisseur</label>
      <input id="champ-recherche-prix" v-model="etat.recherchePrix" type="search" placeholder="Chercher un produit ou fournisseur…" />
    </div>

    <p v-if="tousLesPrix.length" class="legende-prix"><b>Vous</b> : votre prix depuis la facture d'avant, en % et en euros. <b>Marché</b> : les prix français sur 3 mois et sur 1 mois (INSEE).</p>

    <div class="carte liste">
      <template v-if="lignes.length">
        <!-- Un produit en alerte est un lien vers sa Décision ; les autres sont de simples lignes -->
        <template v-for="p in lignes" :key="p.produit + p.fournisseur">
          <component
            :is="alerteDe(p) ? 'a' : 'div'"
            :class="alerteDe(p) ? 'rang haut' : 'rang statique haut'"
            :href="alerteDe(p) ? '#/decision/' + alerteDe(p).id : null"
            @click="alerteDe(p) && (etat.origineRetour = '#/prix')"
          >
            <span class="tuile creme" aria-hidden="true"><LogoProduit :nom="p.produit" /></span>
            <span class="rang-corps">
              <span class="rang-ligne1">
                <span class="rang-titre">{{ sansOrphelin(p.produit) }}</span>
                <span class="rang-valeur">{{ prixU(p.prix, p.unite) }}</span>
              </span>
              <span class="rang-sous">{{ court(p.fournisseur) + ' · ' + dateCourte(p.date) }}</span>
              <FaceAuMarche :prix="p" :alerte="suiviDe(p) ? suiviDe(p).alerte : null" />
              <span v-if="p.moins_cher" class="rang-ligne2" style="margin-top: 6px">
                <span class="pastille baisse" style="padding: 3px 9px; font-size: 13px">Moins cher : {{ court(p.moins_cher.fournisseur) }} à {{ eur(p.moins_cher.prix) }}</span>
              </span>
            </span>
            <Icone v-if="alerteDe(p)" :d="CHEVRON" :taille="17" couleur="#666570" :epaisseur="2.3" />
            <span v-else class="rang-place" aria-hidden="true"></span>
          </component>
          <ActionsDirectes v-if="suiviDe(p)" :suivi="suiviDe(p)" origine="#/prix" class="sous-creme" />
        </template>
      </template>
      <div v-else class="vide">{{ texteVide }}</div>
    </div>

    <button v-if="lignes.length < filtres.length" type="button" class="btn btn-plein" @click="etat.toutVoir = true">Voir les {{ filtres.length }} produits</button>

    <!-- Tout le marché français, famille par famille : sur demande, sur le même écran -->
    <template v-if="aMarche">
      <VueMarche v-if="etat.voirFamilles" :marche="marche" />
      <template v-else>
        <button type="button" class="btn btn-plein" @click="voirFamilles">Voir tout le marché français ({{ marche.lignes.length }} familles)</button>
        <p class="note-bas">Marché : {{ marche.sources }}. Ce sont des tendances, pas des prix au kilo.</p>
      </template>
    </template>
  </template>
</template>
