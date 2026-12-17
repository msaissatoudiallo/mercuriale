/*
  Les adresses de l'application et l'écran affiché pour chacune (ticket #21).

  Mêmes adresses que la démo des CMO (fonction route(), lignes 5261 à 5272) :
    #/                     Aujourd'hui
    #/decision/<id>        Décision sur une alerte
    #/decision/<id>/changer  la même décision, pour changer d'avis
    #/valider/<id>         Valider la lecture d'un document
    #/prix                 Mes prix (et #/marche, ancienne adresse)
    #/historique           Historique des décisions
    #/scanner              Scanner ou importer un document

  Choix : un routeur « par # » (createWebHashHistory), comme la démo. Les liens
  restent les mêmes, et l'application marche chez n'importe quel hébergeur
  sans réglage du serveur (tout reste dans index.html).
*/

import { createRouter, createWebHashHistory } from 'vue-router'
import Aujourdhui from './vues/Aujourdhui.vue'
import Decision from './vues/Decision.vue'
import Valider from './vues/Valider.vue'
import MesPrix from './vues/MesPrix.vue'
import Historique from './vues/Historique.vue'
import Scanner from './vues/Scanner.vue'

// meta.nom : nom de l'écran, utilisé par la coque pour l'onglet actif et le titre.
// meta.sansNav : écrans « profonds » (Décision, Valider), sans barre d'onglets en
// bas sur téléphone, comme dans la démo.
const routes = [
  { path: '/', component: Aujourdhui, meta: { nom: 'aujourdhui' } },
  { path: '/decision/:id(\\d+)', component: Decision, meta: { nom: 'decision', sansNav: true } },
  { path: '/decision/:id(\\d+)/changer', component: Decision, meta: { nom: 'decision', sansNav: true, changer: true } },
  { path: '/valider/:id(\\d+)', component: Valider, meta: { nom: 'valider', sansNav: true } },
  { path: '/prix', component: MesPrix, meta: { nom: 'prix' } },
  // Ancienne adresse de la démo : tout est désormais sur « Mes prix »
  { path: '/marche', redirect: '/prix' },
  { path: '/historique', component: Historique, meta: { nom: 'historique' } },
  { path: '/scanner', component: Scanner, meta: { nom: 'scanner' } },
  // Toute autre adresse revient à Aujourd'hui, comme dans la démo
  { path: '/:autre(.*)*', redirect: '/' },
]

export const routeur = createRouter({
  history: createWebHashHistory(),
  routes,
  // Choix : chaque nouvel écran s'ouvre en haut de page (la démo faisait
  // window.scrollTo(0, 0) à chaque changement d'adresse)
  scrollBehavior() {
    return { top: 0 }
  },
})
