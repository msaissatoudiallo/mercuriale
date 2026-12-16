/*
  Point d'entrée du front Mercuriale.

  Vite charge ce fichier depuis index.html. Il crée l'application Vue à
  partir du composant racine App.vue et l'affiche dans la balise <div id="app">.
*/

import { createApp } from 'vue'
// Choix : les styles globaux sont importés ici, une seule fois, pour
// s'appliquer à toute l'application avant l'affichage du premier écran.
import './style.css'
import App from './App.vue'

createApp(App).mount('#app')
