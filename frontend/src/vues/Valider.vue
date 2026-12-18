<!--
  Écran « Valider » : le boulanger vérifie ce que l'IA a lu sur un document
  avant que les prix soient enregistrés (ticket #21).

  Repris de ecranValider() de la démo des CMO (mini-app/index.html,
  lignes 4306 à 4507) :
    - « J'ai lu 2 lignes », avec une pastille d'état (suspect, photo floue,
      lignes à vérifier, tout est lisible) ;
    - les avertissements : document suspect, date douteuse (avec un champ
      pour la corriger), document plus ancien à valider d'abord ;
    - l'aperçu du document envoyé ;
    - les lignes lues, celles à vérifier en premier, chacune corrigeable ;
    - le plateau : Valider / Refuser, adapté au risque (photo floue :
      « Reprendre la photo » ; suspect : « Refuser ce document » en rouge).
  Rien n'est enregistré sans la validation du boulanger : c'est le principe
  de l'humain dans la boucle.

  Pas d'élément enveloppe : chaque bloc est un enfant direct de <main id="ecran">.
-->

<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import BandeauDanger from '../composants/BandeauDanger.vue'
import Icone from '../composants/Icone.vue'
import PiedAction from '../composants/PiedAction.vue'
import Squelettes from '../composants/Squelettes.vue'
import ApercuDocument from '../composants/valider/ApercuDocument.vue'
import FeuilleCorrection from '../composants/valider/FeuilleCorrection.vue'
import LigneLue from '../composants/valider/LigneLue.vue'
import { enregistrerDate, envoyerValidation } from '../actions.js'
import { etat } from '../etat.js'
import { dateCourte, dateFr, estSuspect, libelleTypeDoc } from '../outils/formats.js'
import { ICONE_BOUCLIER, ICONE_INFO, ICONE_OK, ICONE_PHOTO, RETOUR } from '../outils/icones.js'

const route = useRoute()
const id = computed(() => String(route.params.id))
const d = computed(() => etat.donnees)
// La réponse déjà envoyée sur ce document (ou en cours d'envoi)
const fait = computed(() => etat.validations[id.value] || null)
// Le document à valider
const v = computed(() => d.value && (d.value.a_valider || []).find((x) => String(x.id) === id.value))

// ---------- Réponse enregistrée ----------

const reponseFaite = computed(() => !!fait.value && fait.value.statut !== 'envoi')
const validee = computed(() => !!fait.value && fait.value.statut === 'validee')
const titreFait = computed(() => {
  const f = fait.value
  return f.expiree ? 'Lecture expirée' : f.deja ? 'Déjà traité' : validee.value ? 'Lecture validée' : 'Lecture refusée'
})
const texteFait = computed(() => {
  const f = fait.value
  if (f.expiree) return 'Ce document attendait depuis plus de 7 jours. Renvoyez-le depuis le Scanner.'
  if (f.deja) return "Ce document a déjà été validé ou refusé. Rien n'a été fait une seconde fois."
  if (validee.value) return "Mercuriale enregistre les prix et les compare. S'il y a une hausse, elle apparaît dans Aujourd'hui d'ici quelques secondes."
  if (f.reprendre) return "Rien n'est enregistré. Reprenez la photo : bien à plat, sans reflet, la page entière dans le cadre."
  return "Rien n'est enregistré. Vous pouvez renvoyer une meilleure photo depuis le Scanner."
})

// ---------- Document à valider ----------

const envoi = computed(() => !!fait.value && fait.value.statut === 'envoi')
const floue = computed(() => !!v.value.qualite_image && v.value.qualite_image !== 'nette')
const suspect = computed(() => estSuspect(v.value))
// Sous le titre : dire que c'est une IA qui a lu (AI Act, article 50, #78)
const sousTitre = computed(() => 'Lu par une IA : ' + (v.value.nb_doutes ? "vérifiez les lignes signalées avant d'enregistrer." : "comparez avec votre facture avant d'enregistrer."))
// Un document plus ancien du même fournisseur doit être validé d'abord
const attendre = computed(() => v.value.attendre)
// Une date douteuse : on propose de la corriger
const dateDouteuse = computed(() => !!v.value.avertissement && /date/i.test(v.value.avertissement))
// Ce document en bloque un autre (« Validez d'abord... ») : sa date est peut-être mal lue
const bloqueUnAutre = computed(() => ((etat.donnees && etat.donnees.a_valider) || []).some((x) => x.attendre && String(x.attendre.id) === String(id.value)))
// Le champ date : date douteuse, ordre de validation en jeu (remarque de Jane, PR #68), ou déjà corrigée
const montrerDate = computed(() => dateDouteuse.value || !!attendre.value || bloqueUnAutre.value || !!etat.dates[id.value])

const typeDoc = computed(() => libelleTypeDoc(v.value.type_document))

// Les lignes à vérifier passent en premier (le numéro « i » envoyé au serveur ne change pas)
const lignes = computed(() => (v.value.lignes || []).map((l, idx) => (l.i === undefined ? { ...l, i: idx } : l)))
const lignesAVerifier = computed(() => lignes.value.filter((l) => l.doute))
const lignesSansSouci = computed(() => lignes.value.filter((l) => !l.doute))
const enDeuxGroupes = computed(() => lignesAVerifier.value.length > 0 && lignesSansSouci.value.length > 0)

// Message d'erreur si la réponse n'a pas pu être envoyée
const erreur = ref('')

/** Envoie « valider » ou « refuser » ; en cas d'échec, l'erreur s'affiche en haut. */
function repondreDocument(reponse, reprendre = false) {
  erreur.value = ''
  envoyerValidation(id.value, reponse, reprendre).catch((e) => {
    // 423 : la phrase du serveur dit quel document plus ancien valider d'abord
    // 423 (ordre de validation) et 422 (aucun prix lu) : la phrase du serveur dit
    // quoi faire. Les autres erreurs sont des pannes de connexion.
    erreur.value = e && (e.statut === 423 || e.statut === 422) ? e.message : "La réponse n'a pas pu être envoyée. Vérifiez la connexion, puis réessayez."
  })
}
</script>

<template>
  <!-- Barre du haut : retour, fournisseur et document -->
  <div class="barre-haut">
    <a class="bouton-rond" href="#/" aria-label="Retour"><Icone :d="RETOUR" :taille="21" couleur="#141418" :epaisseur="2.4" /></a>
    <template v-if="!reponseFaite && v">
      <div class="barre-titre">
        <b>{{ v.fournisseur || 'Fournisseur inconnu' }}</b>
        <span class="barre-doc"><span>{{ typeDoc + (v.numero_document ? ' n° ' + v.numero_document : '') }}</span><span class="sep"> · </span><span>{{ dateCourte(v.date_document) }}</span></span>
      </div>
      <span class="barre-espace" aria-hidden="true"></span>
    </template>
  </div>

  <!-- Réponse enregistrée -->
  <template v-if="reponseFaite">
    <section class="carte carte-interne" aria-label="Réponse enregistrée">
      <div class="resultat-tete">
        <span class="resultat-tuile" :style="{ background: validee ? 'var(--pistache-vif)' : 'var(--surface-alt)' }" aria-hidden="true">
          <Icone :d="validee ? ICONE_OK : RETOUR" :taille="26" couleur="#141418" :epaisseur="2.5" />
        </span>
        <h2 style="font-size: 22px">{{ titreFait }}</h2>
      </div>
      <p style="margin: 0; font-size: 16px; line-height: 1.48">{{ texteFait }}</p>
    </section>
    <PiedAction court>
      <div class="pied-action-interne">
        <a v-if="fait.reprendre" class="btn btn-principal btn-plein" href="#/scanner"><Icone :d="ICONE_PHOTO" :taille="20" couleur="#141418" />Reprendre la photo</a>
        <a :class="fait.reprendre ? 'btn-texte' : 'btn btn-principal btn-plein'" href="#/">Retour à Aujourd'hui</a>
      </div>
    </PiedAction>
  </template>

  <!-- Données pas encore arrivées -->
  <Squelettes v-else-if="!d" :nombre="3" />

  <!-- Document inconnu ou déjà traité -->
  <template v-else-if="!v">
    <div class="carte vide">Ce document a déjà été traité.</div>
    <a class="btn btn-principal btn-plein" href="#/">Retour à Aujourd'hui</a>
  </template>

  <template v-else>
    <div v-if="erreur" class="bandeau-danger" role="alert">{{ erreur }}</div>

    <!-- Ordinateur : la lecture et le document à gauche (colonne qui reste visible), les lignes à droite -->
    <div v-if="!etat.mobile" class="grille-valider">
      <div class="valider-apercu-col">
        <div class="valider-resume">
          <div>
            <h1 style="font-size: 28px">J'ai lu {{ v.nb_lignes }} ligne{{ v.nb_lignes > 1 ? 's' : '' }}</h1>
            <span class="sous-titre">{{ sousTitre }}</span>
          </div>
          <span v-if="suspect" class="pastille danger"><Icone :d="ICONE_BOUCLIER" :taille="13" couleur="#FFFFFF" :epaisseur="2.3" />Document suspect</span>
          <span v-else-if="floue" class="pastille ambre">Photo floue</span>
          <span v-else-if="v.nb_doutes" class="pastille ambre">{{ v.nb_doutes }} à vérifier</span>
          <span v-else class="pastille baisse">Tout est lisible</span>
        </div>
        <BandeauDanger v-if="v.avertissement" titre="Attention" :message="v.avertissement" />
        <div v-if="montrerDate" class="carte carte-interne" style="padding: 14px 16px">
          <div class="champ">
            <label for="champ-date">Date imprimée sur le document</label>
            <input id="champ-date" type="date" :value="etat.dates[id] || v.date_document || ''" @change="enregistrerDate(id, $event.target.value)" />
          </div>
        </div>
        <div v-if="attendre" class="encadre-info" role="status">
          <span class="encadre-info-titre"><Icone :d="ICONE_INFO" :taille="15" />Dans l'ordre</span>
          <p class="encadre-info-msg">Validez d'abord {{ v.type_document === 'facture' ? 'la facture' : 'le tarif' }}{{ attendre.numero_document ? ' n° ' + attendre.numero_document : '' }} du {{ dateFr(attendre.date_document) }} de ce fournisseur : sinon la hausse entre les deux ne serait pas vue.</p>
          <a class="btn-texte gauche" :href="'#/valider/' + attendre.id">Ouvrir le document plus ancien</a>
        </div>
        <div v-if="v.informations" class="encadre-info">
          <span class="encadre-info-titre"><Icone :d="ICONE_INFO" :taille="15" />Bon à savoir</span>
          <p class="encadre-info-msg">{{ v.informations }}</p>
        </div>
        <ApercuDocument :id="v.id" />
      </div>
      <div class="grille-col">
        <section class="carte liste" aria-label="Lignes lues">
          <template v-if="enDeuxGroupes">
            <h2 class="liste-groupe ambre">À vérifier ({{ lignesAVerifier.length }})</h2>
            <LigneLue v-for="l in lignesAVerifier" :key="l.i" :doc-id="id" :ligne="l" />
            <h2 class="liste-groupe">Lues sans problème ({{ lignesSansSouci.length }})</h2>
            <LigneLue v-for="l in lignesSansSouci" :key="l.i" :doc-id="id" :ligne="l" />
          </template>
          <LigneLue v-for="l in lignes" v-else :key="l.i" :doc-id="id" :ligne="l" />
        </section>
      </div>
    </div>

    <!-- Téléphone : une colonne, les informations générales en bas -->
    <template v-else>
      <div class="valider-resume">
        <div>
          <h1 style="font-size: 28px">J'ai lu {{ v.nb_lignes }} ligne{{ v.nb_lignes > 1 ? 's' : '' }}</h1>
          <span class="sous-titre">{{ sousTitre }}</span>
        </div>
        <span v-if="suspect" class="pastille danger"><Icone :d="ICONE_BOUCLIER" :taille="13" couleur="#FFFFFF" :epaisseur="2.3" />Document suspect</span>
        <span v-else-if="floue" class="pastille ambre">Photo floue</span>
        <span v-else-if="v.nb_doutes" class="pastille ambre">{{ v.nb_doutes }} à vérifier</span>
        <span v-else class="pastille baisse">Tout est lisible</span>
      </div>
      <BandeauDanger v-if="v.avertissement" titre="Attention" :message="v.avertissement" />
      <div v-if="montrerDate" class="carte carte-interne" style="padding: 14px 16px">
        <div class="champ">
          <label for="champ-date">Date imprimée sur le document</label>
          <input id="champ-date" type="date" :value="etat.dates[id] || v.date_document || ''" @change="enregistrerDate(id, $event.target.value)" />
        </div>
      </div>
      <div v-if="attendre" class="encadre-info" role="status">
        <span class="encadre-info-titre"><Icone :d="ICONE_INFO" :taille="15" />Dans l'ordre</span>
        <p class="encadre-info-msg">Validez d'abord {{ v.type_document === 'facture' ? 'la facture' : 'le tarif' }}{{ attendre.numero_document ? ' n° ' + attendre.numero_document : '' }} du {{ dateFr(attendre.date_document) }} de ce fournisseur : sinon la hausse entre les deux ne serait pas vue.</p>
        <a class="btn-texte gauche" :href="'#/valider/' + attendre.id">Ouvrir le document plus ancien</a>
      </div>
      <ApercuDocument :id="v.id" />
      <section class="carte liste" aria-label="Lignes lues">
        <template v-if="enDeuxGroupes">
          <h2 class="liste-groupe ambre">À vérifier ({{ lignesAVerifier.length }})</h2>
          <LigneLue v-for="l in lignesAVerifier" :key="l.i" :doc-id="id" :ligne="l" />
          <h2 class="liste-groupe">Lues sans problème ({{ lignesSansSouci.length }})</h2>
          <LigneLue v-for="l in lignesSansSouci" :key="l.i" :doc-id="id" :ligne="l" />
        </template>
        <LigneLue v-for="l in lignes" v-else :key="l.i" :doc-id="id" :ligne="l" />
      </section>
      <div v-if="v.informations" class="encadre-info">
        <span class="encadre-info-titre"><Icone :d="ICONE_INFO" :taille="15" />Bon à savoir</span>
        <p class="encadre-info-msg">{{ v.informations }}</p>
      </div>
    </template>

    <!-- Plateau adapté au risque : photo floue, document suspect, ou cas normal -->
    <PiedAction court>
      <div class="pied-action-interne">
        <div v-if="floue" class="pied-ligne-egal">
          <button type="button" class="btn btn-principal btn-plein" :disabled="envoi" @click="repondreDocument('refuser', true)"><Icone :d="ICONE_PHOTO" :taille="20" couleur="#141418" />Reprendre la photo</button>
          <button type="button" class="btn btn-plein" :disabled="envoi || !!attendre" :aria-busy="envoi || null" @click="repondreDocument('valider')">{{ envoi ? 'Envoi…' : 'Valider quand même' }}</button>
        </div>
        <div v-else-if="suspect" class="pied-ligne-actions desktop-ligne">
          <button type="button" class="btn btn-danger btn-plein" :disabled="envoi" @click="repondreDocument('refuser')"><Icone :d="ICONE_BOUCLIER" :taille="19" couleur="#FFFFFF" />Refuser ce document</button>
          <button type="button" class="btn btn-plein" :disabled="envoi || !!attendre" :aria-busy="envoi || null" @click="repondreDocument('valider')">{{ envoi ? 'Envoi…' : 'Valider quand même' }}</button>
        </div>
        <div v-else class="pied-ligne-duo">
          <button type="button" class="btn btn-principal btn-plein" :disabled="envoi || !!attendre" :aria-busy="envoi || null" @click="repondreDocument('valider')">{{ envoi ? 'Envoi…' : 'Valider la lecture' }}</button>
          <button type="button" class="btn btn-plein" :disabled="envoi" @click="repondreDocument('refuser')">Refuser</button>
        </div>
        <p class="pied-promesse">Rien n'est enregistré sans votre validation.</p>
      </div>
    </PiedAction>

    <FeuilleCorrection v-if="etat.sheet && etat.sheet.type === 'correction'" :doc-id="etat.sheet.docId" :ligne="etat.sheet.ligne" @fermer="etat.sheet = null" />
  </template>
</template>
