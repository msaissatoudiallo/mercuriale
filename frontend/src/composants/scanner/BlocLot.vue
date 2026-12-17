<!--
  Envoi groupé du Scanner : plusieurs documents envoyés un par un (ticket #21).

  Repris de blocLot() de la démo des CMO. Chaque document a une pastille
  Facture / Devis, qu'on touche pour changer son type. Une barre de
  progression suit l'envoi ; à la fin, « Renvoyer les échecs » s'il y en a.
  Si l'IA lit un autre type que celui choisi, le boulanger confirme sur la
  ligne du document, sans le renvoyer (ticket #49).
-->

<script setup>
import { computed } from 'vue'
import BandeauDanger from '../BandeauDanger.vue'
import Icone from '../Icone.vue'
import { autreDocument, confirmerTypeLot, envoyerLot } from '../../actions.js'
import { etat } from '../../etat.js'
import { ICONE_INFO } from '../../outils/icones.js'

const s = computed(() => etat.scan)
const nbOk = computed(() => s.value.lot.filter((x) => x.statut === 'ok').length)
const nbErr = computed(() => s.value.lot.filter((x) => x.statut === 'erreur').length)
// Documents dont le boulanger doit confirmer le type
const nbType = computed(() => s.value.lot.filter((x) => x.statut === 'type').length)
const pct = computed(() => Math.round(((nbOk.value + nbErr.value + nbType.value) / s.value.lot.length) * 100))
const fini = computed(() => s.value.lotFini && !s.value.lotEnCours)

// Texte d'état de chaque document
const MARQUE = { attente: 'En attente', envoi: 'Envoi…', ok: 'Envoyé', erreur: 'Échec', type: 'Facture ou devis ?' }

/** Toucher la pastille : facture devient devis, et inversement. */
function changerType(x) {
  x.type = x.type === 'facture' ? 'devis' : 'facture'
}

/** « Renvoyer les échecs » : les documents en échec repartent. */
function renvoyerEchecs() {
  s.value.lot.forEach((x) => {
    if (x.statut === 'erreur') x.statut = 'attente'
  })
  s.value.lotFini = false
  envoyerLot()
}
</script>

<template>
  <p class="sous-titre" style="margin: 0">{{ s.lot.length }} documents, envoyés un par un dans cet ordre. Touchez le type d'un document s'il est faux.</p>
  <div v-if="s.lotEnCours || fini" class="barre-progres" role="progressbar" :aria-valuenow="pct" aria-valuemin="0" aria-valuemax="100"><span :style="{ width: pct + '%' }"></span></div>
  <section class="carte liste" aria-label="Documents à envoyer">
    <div v-for="(x, i) in s.lot" :key="i" class="rang statique" style="min-height: 60px">
      <span class="rang-corps">
        <span class="rang-titre" style="font-size: 15px; word-break: break-word">{{ x.fichier.name }}</span>
        <span class="rang-sous" :style="x.statut === 'erreur' ? 'color:var(--danger);font-weight:700' : x.statut === 'ok' ? 'color:var(--pistache);font-weight:700' : ''">{{ (x.statut === 'erreur' || x.statut === 'type') && x.message ? x.message : MARQUE[x.statut] }}</span>
        <span v-if="x.statut === 'type'" class="lot-types">
          <button type="button" class="btn btn-compact" @click="confirmerTypeLot(x, 'facture')">Facture</button>
          <button type="button" class="btn btn-compact" @click="confirmerTypeLot(x, 'devis')">Devis</button>
        </span>
      </span>
      <button
        v-if="x.statut !== 'type'"
        type="button"
        class="pastille"
        :class="x.type === 'devis' ? 'myrtille' : 'neutre'"
        style="border: none; cursor: pointer"
        :disabled="s.lotEnCours || x.statut === 'ok'"
        :aria-label="'Type : ' + (x.type === 'devis' ? 'devis' : 'facture') + ', toucher pour changer'"
        @click="changerType(x)"
      >{{ x.type === 'devis' ? 'Devis' : 'Facture' }}</button>
    </div>
  </section>
  <div class="encadre-info">
    <span class="encadre-info-titre"><Icone :d="ICONE_INFO" :taille="15" />À savoir</span>
    <p class="encadre-info-msg">Chaque document arrive ensuite dans Aujourd'hui, rubrique « À valider », rangé par date. Mercuriale vous fait valider les factures d'un même fournisseur dans l'ordre : les hausses se calculent au moment de la validation. Évitez de mettre deux fois le même document dans un envoi.</p>
  </div>

  <template v-if="fini">
    <BandeauDanger v-if="nbErr" titre="Envois incomplets" :message="nbErr + ' envoi(s) en échec. Touchez « Renvoyer les échecs ».'" />
    <div v-if="nbType" class="carte carte-interne" style="padding: 16px 18px">
      <span style="font-weight: 700">{{ nbType }} document{{ nbType > 1 ? 's' : '' }} à confirmer : facture ou devis ?</span>
    </div>
    <div v-if="!nbErr && !nbType" class="carte carte-interne" style="padding: 16px 18px">
      <span style="font-weight: 700; color: var(--pistache)">Les {{ nbOk }} documents sont envoyés.</span>
      <span class="rang-sous">Ils arrivent dans Aujourd'hui, rubrique « À valider », d'ici une à deux minutes.</span>
    </div>
    <button v-if="nbErr" type="button" class="btn btn-principal btn-plein" @click="renvoyerEchecs">Renvoyer les échecs</button>
    <a class="btn btn-plein" href="#/">Retour à Aujourd'hui</a>
  </template>
  <button v-else type="button" class="btn btn-principal btn-plein" :disabled="s.lotEnCours" :aria-busy="s.lotEnCours || null" @click="envoyerLot">
    {{ s.lotEnCours ? 'Envoi ' + Math.min(nbOk + nbErr + nbType + 1, s.lot.length) + ' sur ' + s.lot.length + '…' : 'Envoyer les ' + s.lot.length + ' documents' }}
  </button>
  <button type="button" class="btn-texte btn-plein" :disabled="s.lotEnCours" @click="autreDocument">{{ fini ? "Envoyer d'autres documents" : 'Annuler' }}</button>
</template>

<style scoped>
/* Les deux choix « Facture / Devis », sous le nom du document */
.lot-types {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}
</style>
