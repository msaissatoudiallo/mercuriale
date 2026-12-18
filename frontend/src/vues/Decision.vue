<!--
  Écran « Décision » : le boulanger décide quoi faire d'une alerte de prix
  (ticket #21).

  Repris de ecranDecision() de la démo des CMO (mini-app/index.html,
  lignes 4108 à 4285). Trois cas :
    1. la décision vient d'être prise : « C'est noté », et le message de
       négociation à envoyer soi-même s'il a choisi de négocier ;
    2. la décision était déjà prise (ouverte depuis « Dernières décisions ») :
       « Votre décision du ... » et le bouton « Changer d'avis » ;
    3. l'alerte attend une décision (ou il change d'avis) : le prix, le
       marché, et trois boutons Négocier / Passer chez ... / Garder.
  « Changer d'avis » est une étape à part (#/decision/<id>/changer) : le
  bouton Retour, comme celui du téléphone, ramène à la décision prise.

  Rien n'est jamais envoyé au fournisseur : c'est le boulanger qui envoie.
  Pas d'élément enveloppe : chaque bloc est un enfant direct de <main id="ecran">.
-->

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icone from '../composants/Icone.vue'
import PiedAction from '../composants/PiedAction.vue'
import Squelettes from '../composants/Squelettes.vue'
import BlocMarche from '../composants/decision/BlocMarche.vue'
import BoutonsPartage from '../composants/decision/BoutonsPartage.vue'
import CartePrix from '../composants/decision/CartePrix.vue'
import FeuilleChanger from '../composants/decision/FeuilleChanger.vue'
import { annulerDecision, envoyerDecision } from '../actions.js'
import { etat } from '../etat.js'
import { court, dateFr, eur0, sansOrphelin } from '../outils/formats.js'
import { ICONE_CHANGER, ICONE_GARDER, ICONE_INFO, ICONE_NEGO, ICONE_OK, RETOUR } from '../outils/icones.js'

const route = useRoute()
// Transparence (AI Act, article 50 ; docs/RGPD.md section 8, #78) : le message est
// rédigé par l'IA, ou par un texte modèle si elle est saturée ; les chiffres sont
// toujours vérifiés par le code. D'où « automatiquement (IA) ».
const MENTION_IA = "Brouillon rédigé automatiquement (IA) : les chiffres sont vérifiés par Mercuriale. Relisez-le avant d'envoyer."
const router = useRouter()

const id = computed(() => String(route.params.id))
const d = computed(() => etat.donnees)
// Cas 1 : la décision qu'on vient de prendre sur cet écran
const resultat = computed(() => etat.resultats[id.value] || null)
// Cas 2 : une décision déjà enregistrée pour cette alerte
const decidee = computed(() => {
  if (resultat.value || !d.value) return null
  if ((d.value.a_decider || []).some((x) => String(x.id) === id.value)) return null
  return (d.value.decisions || []).find((x) => String(x.alerte_id) === id.value && x.alerte) || null
})
// L'alerte affichée, quel que soit le cas
const alerte = computed(() => {
  if (resultat.value) return resultat.value.alerte
  const ouverte = d.value && (d.value.a_decider || []).find((x) => String(x.id) === id.value)
  return ouverte || (decidee.value && decidee.value.alerte) || null
})
// Vrai sur l'étape « Changer d'avis » d'une décision déjà prise
const changer = computed(() => !!decidee.value && !!route.meta.changer)

// Le prix monte, même si l'on ne sait pas encore ce que ça pèse par mois
const monte = computed(() => !!alerte.value && Number(alerte.value.variation_pct) > 0)
const ailleurs = computed(() => !!alerte.value && !!alerte.value.fournisseur_moins_cher && Number(alerte.value.ecart_pct) > 0)

// ---------- Bouton Retour ----------

const retourHref = computed(() => (changer.value ? '#/decision/' + id.value : etat.origineRetour || '#/'))

/**
 * Venu par le bouton « Changer d'avis » : le retour défait cette étape
 * (history.back) pour que le retour du téléphone ne ramène pas ensuite sur
 * les choix. Comportement de la démo.
 */
function auRetour(e) {
  if (changer.value && etat.venuDeDecision === id.value) {
    e.preventDefault()
    history.back()
  }
}

// ---------- Décider ----------

// Envoi en cours : les boutons sont désactivés (pas de double décision)
const envoi = ref(false)
// Le bouton cliqué, marqué « occupé » pendant l'envoi
const choixEnCours = ref('')
// Message d'erreur si la décision n'a pas pu être enregistrée
const erreur = ref('')

/** Enregistre le choix ; en cas d'échec, les boutons reviennent et l'erreur s'affiche. */
function decider(choix) {
  if (envoi.value) return
  envoi.value = true
  choixEnCours.value = choix
  erreur.value = ''
  envoyerDecision(alerte.value, choix, changer.value)
    .catch((e) => {
      // 409 (mode réel) : une décision existe déjà pour cette alerte (autre
      // onglet, autre appareil). Ce n'est pas une panne : on affiche la phrase
      // du serveur, qui dit quoi faire (« Utilisez « Changer d'avis » »).
      erreur.value = e && e.statut === 409 ? e.message : "La décision n'a pas pu être enregistrée. Réessayez."
    })
    .finally(() => {
      envoi.value = false
      choixEnCours.value = ''
    })
}

/** « Annuler » juste après la décision : l'alerte revient dans « À décider », sur cet écran. */
function annuler() {
  if (envoi.value) return
  envoi.value = true
  erreur.value = ''
  annulerDecision(alerte.value)
    .catch(() => { erreur.value = "La décision n'a pas pu être annulée. Réessayez." })
    .finally(() => { envoi.value = false })
}

/** « Passer chez ... » : s'il y a des doutes, on les montre d'abord dans la feuille du bas. */
function passer() {
  if (ailleurs.value && alerte.value.doutes) etat.sheet = { type: 'changer' }
  else decider('Changer de fournisseur')
}

/** Confirmation dans la feuille : on la ferme, puis on enregistre. */
function confirmerPasser() {
  etat.sheet = null
  decider('Changer de fournisseur')
}

/**
 * Choix fait depuis une liste (Négocier / Changer de fournisseur, #49) : il
 * part dès l'arrivée sur cet écran, une seule fois. Repris de
 * lancerDirecte() de la démo des CMO.
 */
onMounted(() => {
  const directe = etat.directe
  etat.directe = null
  if (!directe || directe.id !== id.value || !aDecider.value) return
  if (directe.choix === 'Changer de fournisseur') passer()
  else decider(directe.choix)
})

/** « Changer d'avis » : on retient d'où l'on vient, puis on ouvre l'étape à part. */
function changerAvis() {
  etat.venuDeDecision = id.value
  router.push('/decision/' + id.value + '/changer')
}

// ---------- Textes des cas 1 et 2 ----------

/** Phrase courte d'une décision : « négocier avec Leduc », « garder Leduc », « passer chez Bocage ». */
function libelleDecision(choix, a) {
  if (choix === 'Négocier') return 'négocier avec ' + court(a.fournisseur)
  if (choix === 'Garder') return 'garder ' + court(a.fournisseur)
  return 'passer chez ' + court(a.fournisseur_moins_cher || 'un autre fournisseur')
}

/** Majuscule en tête de phrase (pour les titres). */
function majuscule(s) {
  return s.charAt(0).toUpperCase() + s.slice(1)
}

// Cas 1 : titre, texte et couleur de la carte « C'est noté », selon le choix
const confirmation = computed(() => {
  if (!resultat.value) return null
  const a = alerte.value
  return {
    'Négocier': { titre: 'Message prêt à envoyer', texte: 'Voici un message pour votre commercial ' + court(a.fournisseur) + '. Relisez-le et envoyez-le vous-même : Mercuriale ne contacte jamais vos fournisseurs.', fond: 'var(--beurre)', icone: ICONE_NEGO },
    'Changer de fournisseur': { titre: court(a.fournisseur_moins_cher || 'Nouveau fournisseur') + ', pour ce produit', texte: "C'est noté. Avant de changer, vérifiez la qualité, le conditionnement, le franco de port et les délais de livraison. Testez une fournée.", fond: 'var(--pistache-vif)', icone: ICONE_CHANGER },
    'Garder': { titre: 'Vous gardez ' + court(a.fournisseur), texte: "C'est noté. Mercuriale vous reparlera de ce produit seulement si son prix bouge encore.", fond: 'var(--surface-alt)', icone: ICONE_GARDER },
  }[resultat.value.choix]
})

// Le message de négociation est-il à montrer (cas 1 ou 2, choix « Négocier ») ?
const negoResultat = computed(() => !!resultat.value && resultat.value.choix === 'Négocier' && !!alerte.value.message_negociation)
const negoDecidee = computed(() => !!decidee.value && decidee.value.choix === 'Négocier' && !!alerte.value.message_negociation)
// Date d'envoi du message de négociation, s'il est déjà parti (cas 1 ou 2)
const envoyeLe = computed(() => (resultat.value || decidee.value || {}).message_envoye_le || null)
// Cas 3 : on décide (alerte ouverte, ou changement d'avis)
const aDecider = computed(() => !!alerte.value && !resultat.value && (!decidee.value || changer.value))
</script>

<template>
  <!-- Barre du haut : retour, nom du produit et fournisseur -->
  <div class="barre-haut">
    <a class="bouton-rond" :href="retourHref" :aria-label="changer ? 'Retour à votre décision' : 'Retour'" @click="auRetour">
      <Icone :d="RETOUR" :taille="21" couleur="#141418" :epaisseur="2.4" />
    </a>
    <div v-if="alerte" class="barre-titre">
      <h1 class="barre-titre-h1">{{ sansOrphelin(alerte.produit) }}</h1>
      <span>{{ alerte.fournisseur }}</span>
    </div>
    <span v-if="alerte" class="barre-espace" aria-hidden="true"></span>
  </div>

  <!-- Données pas encore arrivées -->
  <Squelettes v-if="!d && !resultat" :nombre="2" />

  <!-- Alerte inconnue ou déjà traitée -->
  <template v-else-if="!alerte">
    <div class="carte vide">Cette alerte a déjà été traitée.</div>
    <a class="btn btn-principal btn-plein" href="#/">Retour à Aujourd'hui</a>
  </template>

  <!-- Cas 1 : la décision vient d'être prise -->
  <template v-else-if="resultat">
    <CartePrix :alerte="alerte" />
    <section class="carte carte-interne" aria-label="Votre décision">
      <div class="resultat-tete">
        <span class="resultat-tuile" :style="{ background: confirmation.fond }" aria-hidden="true"><Icone :d="confirmation.icone" :taille="26" couleur="#141418" /></span>
        <h2 style="font-size: 22px">{{ confirmation.titre }}</h2>
      </div>
      <p style="margin: 0; font-size: 16px; line-height: 1.48">{{ confirmation.texte }}</p>
      <div v-if="negoResultat" class="message-box">{{ alerte.message_negociation }}</div>
      <p v-if="negoResultat" class="note-bas">{{ MENTION_IA }}</p>
      <p v-if="negoResultat && envoyeLe" class="message-envoye"><Icone :d="ICONE_OK" :taille="16" />Message copié ou envoyé le {{ dateFr(envoyeLe) }}</p>
    </section>
    <div v-if="erreur" class="bandeau-danger" role="alert">{{ erreur }}</div>
    <!-- Une erreur de clic se corrige ici, sans repasser par « Changer d'avis » (test du 18/12) -->
    <div class="suite-decision">
      <button type="button" class="btn-texte sec" :disabled="envoi" @click="annuler">Annuler cette décision</button>
      <!-- Avec un message à envoyer, le retour passe dans la page et le plateau garde les boutons du message -->
      <a v-if="negoResultat" class="btn-texte" href="#/">Retour à Aujourd'hui</a>
    </div>
    <PiedAction court>
      <div class="pied-action-interne">
        <BoutonsPartage v-if="negoResultat" :message="alerte.message_negociation" :alerte-id="alerte.id" :envoye-le="envoyeLe" />
        <a v-else class="btn btn-principal btn-plein" href="#/">Retour à Aujourd'hui</a>
      </div>
    </PiedAction>
  </template>

  <!-- Cas 2 : décision déjà prise, relue depuis « Dernières décisions » -->
  <template v-else-if="decidee && !changer">
    <CartePrix :alerte="alerte" />
    <section class="carte carte-interne" aria-label="Votre décision">
      <span class="rang-sous">Votre décision du {{ dateFr(decidee.date) }}</span>
      <h2 style="font-size: 22px">{{ majuscule(libelleDecision(decidee.choix, alerte)) }}</h2>
      <template v-if="negoDecidee">
        <p class="rang-sous" style="margin: 0">Relisez-le et envoyez-le vous-même : Mercuriale ne contacte jamais vos fournisseurs.</p>
        <div class="message-box">{{ alerte.message_negociation }}</div>
        <p class="note-bas">{{ MENTION_IA }}</p>
        <p v-if="envoyeLe" class="message-envoye"><Icone :d="ICONE_OK" :taille="16" />Message copié ou envoyé le {{ dateFr(envoyeLe) }}</p>
      </template>
    </section>
    <div class="suite-decision">
      <button type="button" :class="negoDecidee ? 'btn-texte' : 'btn btn-plein'" @click="changerAvis">Changer d'avis</button>
    </div>
    <!-- Plateau seulement s'il y a un message à envoyer -->
    <PiedAction v-if="negoDecidee" court>
      <div class="pied-action-interne"><BoutonsPartage :message="alerte.message_negociation" :alerte-id="alerte.id" :envoye-le="envoyeLe" /></div>
    </PiedAction>
  </template>

  <!-- Cas 3 : l'alerte attend une décision (ou il change d'avis) -->
  <template v-else-if="aDecider">
    <div v-if="erreur" class="bandeau-danger" role="alert">{{ erreur }}</div>
    <!-- Sans ce rappel, l'écran « Changer d'avis » ressemblerait à une alerte neuve -->
    <p v-if="changer" class="rang-sous rappel-changer">Vous changez d'avis. Décision actuelle : {{ libelleDecision(decidee.choix, alerte) }}.</p>

    <!-- Ordinateur : le prix à gauche, le marché à droite -->
    <div v-if="!etat.mobile" class="grille-decision">
      <div class="grille-col">
        <CartePrix :alerte="alerte" comparatif />
        <div v-if="alerte.doutes" id="bloc-doutes" class="encadre-info">
          <span class="encadre-info-titre"><Icone :d="ICONE_INFO" :taille="15" />À savoir avant de changer</span>
          <p class="encadre-info-msg">{{ alerte.doutes }}</p>
        </div>
        <p v-if="alerte.sources" class="note-bas">Sources : {{ alerte.sources }}</p>
      </div>
      <div class="grille-col">
        <BlocMarche :alerte="alerte" :hausse="monte" />
      </div>
    </div>
    <!-- Téléphone : une colonne -->
    <template v-else>
      <CartePrix :alerte="alerte" comparatif />
      <BlocMarche :alerte="alerte" :hausse="monte" />
      <div v-if="alerte.doutes" id="bloc-doutes" class="encadre-info">
        <span class="encadre-info-titre"><Icone :d="ICONE_INFO" :taille="15" />À savoir avant de changer</span>
        <p class="encadre-info-msg">{{ alerte.doutes }}</p>
      </div>
      <p v-if="alerte.sources" class="note-bas">Sources : {{ alerte.sources }}</p>
    </template>

    <!-- Plateau : le plus court possible ; les doutes s'affichent au moment de changer -->
    <PiedAction court>
      <div class="pied-action-interne">
        <!-- Téléphone : « Négocier » en grand, puis « Passer » (ou « Changer ») et « Garder » côte à côte -->
        <div v-if="etat.mobile" class="pied-ligne-actions">
          <button type="button" class="btn btn-principal btn-plein btn-double-ligne" :disabled="envoi" :aria-busy="choixEnCours === 'Négocier' || null" @click="decider('Négocier')">
            <span class="btn-ligne"><Icone :d="ICONE_NEGO" :taille="20" couleur="#141418" />Négocier avec {{ court(alerte.fournisseur) }}</span>
            <span class="btn-sous neutre">Rien n'est envoyé au fournisseur</span>
          </button>
          <div class="pied-ligne-duo" :class="{ 'sans-nom': !ailleurs }">
            <button type="button" class="btn btn-plein btn-double-ligne" :disabled="envoi" :aria-busy="choixEnCours === 'Changer de fournisseur' || null" @click="passer">
              <span>{{ ailleurs ? 'Passer chez ' + court(alerte.fournisseur_moins_cher) : 'Changer de fournisseur' }}</span>
              <span v-if="ailleurs && Number(alerte.economie_mensuelle) > 0" class="btn-sous">−{{ eur0(alerte.economie_mensuelle) }}/mois</span>
            </button>
            <button type="button" class="btn btn-plein" :disabled="envoi" :aria-busy="choixEnCours === 'Garder' || null" @click="decider('Garder')">
              <Icone :d="ICONE_GARDER" :taille="19" couleur="#141418" />Garder
            </button>
          </div>
        </div>
        <!-- Ordinateur : les trois boutons sur une rangée -->
        <div v-else class="pied-ligne-actions desktop-ligne">
          <button type="button" class="btn btn-principal btn-plein btn-double-ligne" :disabled="envoi" :aria-busy="choixEnCours === 'Négocier' || null" @click="decider('Négocier')">
            <span class="btn-ligne"><Icone :d="ICONE_NEGO" :taille="20" couleur="#141418" />Négocier avec {{ court(alerte.fournisseur) }}</span>
            <span class="btn-sous neutre">Rien n'est envoyé au fournisseur</span>
          </button>
          <button type="button" class="btn btn-plein btn-double-ligne" :disabled="envoi" :aria-busy="choixEnCours === 'Changer de fournisseur' || null" @click="passer">
            <span>{{ ailleurs ? 'Passer chez ' + court(alerte.fournisseur_moins_cher) : 'Changer de fournisseur' }}</span>
            <span v-if="ailleurs && Number(alerte.economie_mensuelle) > 0" class="btn-sous">−{{ eur0(alerte.economie_mensuelle) }}/mois</span>
          </button>
          <button type="button" class="btn btn-plein" :disabled="envoi" :aria-busy="choixEnCours === 'Garder' || null" @click="decider('Garder')">
            <Icone :d="ICONE_GARDER" :taille="19" couleur="#141418" />Garder
          </button>
        </div>
      </div>
    </PiedAction>

    <FeuilleChanger v-if="etat.sheet && etat.sheet.type === 'changer'" :alerte="alerte" @confirmer="confirmerPasser" @fermer="etat.sheet = null" />
  </template>
</template>
