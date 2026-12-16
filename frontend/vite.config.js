/*
  Configuration de Vite, l'outil qui sert le front en développement
  (npm run dev) et le construit pour la mise en ligne (npm run build).
*/

import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// Documentation : https://vite.dev/config/
export default defineConfig({
  // Choix : le module Vue apprend à Vite à lire les fichiers .vue
  // (composants qui regroupent HTML, CSS et JavaScript).
  plugins: [vue()],
})
