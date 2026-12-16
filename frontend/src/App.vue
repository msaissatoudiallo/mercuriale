<!--
  Composant racine de l'application Mercuriale (ticket #7).

  Pour l'instant, une page d'accueil qui affiche le nom de l'application :
  c'est le squelette qui prouve que le projet Vue démarre. Les écrans de la
  démo des CMO (Aujourd'hui, Scanner, Mes prix...) viendront dans d'autres
  tickets, et l'appel au backend arrive avec le ticket #8.
-->

<template>
  <!-- Choix : une balise <main> plutôt qu'une <div>, pour que les lecteurs
       d'écran reconnaissent le contenu principal de la page. -->
  <main class="accueil">
    <h1>Mercuriale</h1>
  </main>
</template>

<style scoped>
/* "scoped" : ces règles ne s'appliquent qu'à ce composant, elles ne
   débordent pas sur les futurs écrans. */

/* Choix : centrer le titre dans toute la hauteur de l'écran, pour une page
   d'accueil lisible sur téléphone comme sur PC. */
.accueil {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
