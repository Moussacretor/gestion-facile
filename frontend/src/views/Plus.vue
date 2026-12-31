<template>
  <div class="plus-page">

    <div class="page-header">
      <h1>Plus</h1>
      <p>Retrouvez les autres fonctionnalités de gestion.</p>
    </div>

    <div class="menu-grille">

      <RouterLink to="/inventaires" class="menu-carte">
        <div class="menu-icone">📋</div>
        <div class="menu-infos">
          <h3>Inventaires</h3>
          <p>Compter et contrôler les stocks physiques.</p>
        </div>
        <span class="fleche">›</span>
      </RouterLink>

      <RouterLink to="/alertes" class="menu-carte">
        <div class="menu-icone">⚠️</div>
        <div class="menu-infos">
          <h3>Alertes de stock</h3>
          <p>Consulter les articles en stock faible.</p>
        </div>
        <span class="fleche">›</span>
      </RouterLink>

      <div class="menu-carte">
        <div class="menu-icone">📊</div>
        <div class="menu-infos">
          <h3>Rapports</h3>
          <p>Consulter les rapports de gestion.</p>
          <small>Bientôt disponible</small>
        </div>
      </div>

      <RouterLink to="/tresorerie" class="menu-carte">
        <div class="menu-icone">💰</div>
        <div class="menu-infos">
          <h3>Trésorerie</h3>
          <p>Suivre les entrées et sorties d'argent.</p>
          <small>Ouvrir le module</small>
        </div>
        <span class="fleche">›</span>
      </RouterLink>

      <div class="menu-carte">
        <div class="menu-icone">⚙️</div>
        <div class="menu-infos">
          <h3>Paramètres</h3>
          <p>Configurer votre application.</p>
          <small>Bientôt disponible</small>
        </div>
      </div>

    </div>

  </div>
</template>

<script setup>
defineOptions({ name: 'VuePlus' })
</script>

<style scoped>
.plus-page {
  padding: 24px;
}

.page-header {
  margin-bottom: 25px;
  margin-top: 50px;
}

.page-header h1 {
  margin-bottom: 8px;
}

.page-header p {
  color: #777;
}

.menu-grille {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 15px;
}

.menu-carte {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 20px;
  background: white;
  border-radius: 12px;
  text-decoration: none;
  color: #222;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.menu-icone {
  font-size: 30px;
}

.menu-infos {
  flex: 1;
}

.menu-infos h3 {
  margin: 0 0 7px;
  font-size: 16px;
}

.menu-infos p {
  margin: 0;
  color: #777;
  font-size: 13px;
}

.menu-infos small {
  display: inline-block;
  margin-top: 8px;
  color: #198754;
}

.fleche {
  font-size: 25px;
  color: #999;
}

@media (max-width: 600px) {
  .plus-page {
    padding: 15px;
  }

  .menu-grille {
    grid-template-columns: 1fr;
  }
}
</style>
