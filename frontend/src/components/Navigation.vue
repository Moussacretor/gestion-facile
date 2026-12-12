<template>
  <nav class="navigation">
    <RouterLink to="/" class="lien" active-class="actif" exact-active-class="actif">
      <span class="icone">⌂</span>
      <span>Accueil</span>
    </RouterLink>


<RouterLink to="/ventes" class="lien" active-class="actif">
  <span class="icone">↗</span>
  <span>Ventes</span>
</RouterLink>

<RouterLink to="/achats" class="lien" active-class="actif">
  <span class="icone">↙</span>
  <span>Achats</span>
</RouterLink>

<RouterLink to="/articles" class="lien" active-class="actif">
  <span class="icone">▦</span>
  <span>Articles</span>
</RouterLink>

<RouterLink to="/stocks" class="lien" active-class="actif"> 
  <span class="icone">▤</span> 
  <span>Stocks</span> 
</RouterLink>

<RouterLink to="/alertes" class="lien" active-class="actif">
  <span class="icone">⚠</span>
  <span>Alertes</span>
</RouterLink>

<RouterLink to="/plus" class="lien" active-class="actif">
  <span class="icone">•••</span>
  <span>Plus</span>
</RouterLink>


  </nav>
</template>

<style scoped>
.navigation {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 100;
  display: flex;
  justify-content: space-around;
  align-items: center;
  padding: 10px 4px calc(10px + env(safe-area-inset-bottom));
  background: #ffffff;
  border-top: 1px solid #e2e8f0;
  box-shadow: 0 -4px 20px rgba(15, 23, 42, 0.05);
}

.lien {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  text-decoration: none;
  color: #64748b;
  font-size: 12px;
  font-weight: 500;
}

.icone {
  font-size: 23px;
  line-height: 1;
}

.actif {
  color: #15803d;
  font-weight: 700;
}

@media (min-width: 768px) {
  .navigation {
    top: 0;
    bottom: auto;
    justify-content: flex-start;
    gap: 30px;
    padding: 18px 5%;
  }

  .lien {
    flex: initial;
    flex-direction: row;
    gap: 8px;
    font-size: 14px;
  }
}
</style>
