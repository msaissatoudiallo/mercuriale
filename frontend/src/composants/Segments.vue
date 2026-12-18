<!--
  Choix entre deux ou trois options sur un rail, avec un « pouce » qui glisse
  sous l'option choisie (ticket #21).

  Repris de la classe .segments et de poserPouces() de la démo des CMO.
  Servira au Scanner (Facture / Devis) et à Mes prix (filtres).
  Utilisation : <Segments v-model="choix" :options="[...]" etiquette="..." />
-->

<script setup>
import { computed, nextTick, ref, watch } from 'vue'

const props = defineProps({
  // Les options : [{ valeur, libelle }]
  options: { type: Array, required: true },
  // L'option choisie (v-model)
  modelValue: { type: [String, Number], required: true },
  // Nom du groupe, lu par les lecteurs d'écran
  etiquette: { type: String, required: true },
})
const emit = defineEmits(['update:modelValue'])

const rail = ref(null)
const pouce = ref(null)
const index = computed(() => props.options.findIndex((o) => o.valeur === props.modelValue))

// Courbe « ressort doux » de la démo, et préférence « moins d'animations »
const RESSORT_DOUX = 'cubic-bezier(0.34, 1.32, 0.64, 1)'
const REDUIT = window.matchMedia('(prefers-reduced-motion: reduce)')

/**
 * Le choix change : le pouce glisse de l'ancienne option vers la nouvelle.
 * Le CSS le place déjà au bon endroit (--i) ; on joue seulement le trajet.
 */
watch(index, async (nouveau, ancien) => {
  await nextTick()
  if (ancien < 0 || nouveau < 0 || REDUIT.matches || !pouce.value?.animate) return
  const boutons = rail.value.querySelectorAll('button')
  const pas = boutons[ancien].offsetLeft - boutons[nouveau].offsetLeft
  pouce.value.animate([{ transform: 'translate3d(' + pas + 'px, 0, 0)' }, { transform: 'translate3d(0, 0, 0)' }], { duration: 460, easing: RESSORT_DOUX })
})
</script>

<template>
  <div ref="rail" class="segments a-pouce" :class="{ trois: options.length === 3 }" role="group" :aria-label="etiquette" :style="{ '--n': options.length, '--i': index }">
    <button v-for="o in options" :key="o.valeur" type="button" :aria-pressed="o.valeur === modelValue ? 'true' : 'false'" @click="emit('update:modelValue', o.valeur)">{{ o.libelle }}</button>
    <span ref="pouce" class="seg-pouce" aria-hidden="true"></span>
  </div>
</template>
