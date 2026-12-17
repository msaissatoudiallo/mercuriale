/*
  Point d'entrée du front Mercuriale.

  Vite charge ce fichier depuis index.html. Il crée l'application Vue à
  partir du composant racine App.vue (la coque), lui ajoute le routeur qui
  choisit l'écran, et l'affiche dans la balise <div id="app">.
*/

import { createApp } from 'vue'

// Polices de la démo des CMO, installées avec npm (paquets @fontsource).
// Choix : les héberger avec l'application plutôt que de les charger depuis
// Google Fonts, pour qu'aucune adresse IP de visiteur ne parte chez Google
// (argument RGPD). Seules les graisses utilisées par la démo sont importées,
// pour ne pas alourdir la page.
// Titres : Bricolage Grotesque, version variable avec l'axe de taille
// optique (opsz), comme le lien Google Fonts de la démo.
import '@fontsource-variable/bricolage-grotesque/opsz.css'
// Texte courant : Figtree, graisses 400 à 700.
import '@fontsource/figtree/400.css'
import '@fontsource/figtree/500.css'
import '@fontsource/figtree/600.css'
import '@fontsource/figtree/700.css'
// Chiffres et codes : DM Mono, graisses 400 et 500.
import '@fontsource/dm-mono/400.css'
import '@fontsource/dm-mono/500.css'

// Choix : les styles globaux sont importés après les polices et une seule
// fois, pour s'appliquer à toute l'application avant le premier écran.
import './style.css'
import App from './App.vue'
// Le routeur choisit l'écran à afficher selon l'adresse (#/, #/prix...) : voir routeur.js
import { routeur } from './routeur.js'

createApp(App).use(routeur).mount('#app')
