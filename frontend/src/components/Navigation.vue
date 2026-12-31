<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'

defineOptions({ name: 'BarreNavigation' })

const route = useRoute()
const auth = useAuthStore()
const menuMobileOuvert = ref(false)

const liensBase = [
  { to: '/', label: 'Accueil', name: 'accueil', icon: 'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z', principal: true },
  { to: '/ventes', label: 'Ventes', name: 'ventes', icon: 'M4 19V5m0 14h16M7 15l4-4 3 2 5-6', principal: true },
  { to: '/achats', label: 'Achats', name: 'achats', icon: 'M3 7h18l-2 13H5L3 7Zm4 0a5 5 0 0 1 10 0', principal: true },
  { to: '/articles', label: 'Articles', name: 'articles', icon: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z', principal: true },
  { to: '/stocks', label: 'Stocks', name: 'stocks', icon: 'M3 7.5 12 3l9 4.5-9 4.5zM3 12l9 4.5 9-4.5M3 16.5 12 21l9-4.5M12 12v9' },
  { to: '/inventaires', label: 'Inventaires', name: 'inventaires', icon: 'M8 4h8M9 3h6v3H9zM6 5H4v16h16V5h-2M8 11h8M8 15h8M8 18h5' },
  { to: '/alertes', label: 'Alertes', name: 'alertes', icon: 'M12 3 2.8 20h18.4L12 3Zm0 6v5m0 3h.01' },
  { to: '/tresorerie', label: 'Trésorerie', name: 'tresorerie', icon: 'M3 7h18v13H3zM3 7l2-4h14l2 4M15 13h3M6 7V3' },
  { to: '/plus', label: 'Plus', name: 'plus', icon: 'M5 12h.01M12 12h.01M19 12h.01', more: true },
]

const liens = computed(() => [
  ...liensBase,
  ...(auth.entrepriseActive ? [{ to: '/clients', label: 'Clients', name: 'clients', icon: 'M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2m6-10a4 4 0 1 0 0-8 4 4 0 0 0 0 8m7 1a4 4 0 0 1 3 4v2m-3-17a4 4 0 0 1 0 8' }] : []),
  ...(['ADMINISTRATEUR', 'GERANT'].includes(auth.roleActif) ? [{ to: '/fournisseurs', label: 'Fournisseurs', name: 'fournisseurs', icon: 'M3 7h18l-2 13H5L3 7Zm4 0a5 5 0 0 1 10 0M8 13h8' }] : []),
  ...(auth.entrepriseActive ? [{ to: '/entreprises', label: 'Mes entreprises', name: 'entreprises', icon: 'M3 21h18M5 21V7l7-4 7 4v14M9 10h1m4 0h1M9 14h1m4 0h1M10 21v-4h4v4' }] : []),
  ...(auth.roleActif === 'ADMINISTRATEUR' ? [{ to: '/membres', label: 'Membres', name: 'membres', icon: 'M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2m6-10a4 4 0 1 0 0-8 4 4 0 0 0 0 8m7 1a4 4 0 0 1 3 4v2m-3-17a4 4 0 0 1 0 8' }] : []),
  ...(auth.estSuperadministrateurPlateforme ? [{ to: '/plateforme/entreprises', label: 'Plateforme', name: 'plateforme-entreprises', icon: 'M3 21h18M5 21V7l7-4 7 4v14M9 10h1m4 0h1M9 14h1m4 0h1M10 21v-4h4v4' }] : []),
])
const liensPrincipaux = computed(() => liens.value.filter(lien => lien.principal))
const lienCourant = nom => route.name === nom

function fermerMenu() {
  menuMobileOuvert.value = false
}

function gererToucheEchap(event) {
  if (event.key === 'Escape') fermerMenu()
}

watch(() => route.fullPath, fermerMenu)

onMounted(() => window.addEventListener('keydown', gererToucheEchap))
onBeforeUnmount(() => window.removeEventListener('keydown', gererToucheEchap))
</script>

<template>
  <aside class="navigation-laterale" aria-label="Navigation principale">
    <RouterLink class="marque" to="/" aria-label="Gestion Facile, accueil">
      <span class="marque-icone" aria-hidden="true">
        <svg viewBox="0 0 24 24"><path d="M4 19V5m0 14h16M8 15l3-3 3 2 5-6" /></svg>
      </span>
      <span class="marque-texte"><strong>Gestion Facile</strong><small>Gestion commerciale</small></span>
    </RouterLink>

    <p class="titre-navigation">ESPACE DE TRAVAIL</p>
    <nav class="liste-navigation">
      <RouterLink
      v-for="lien in liens"
        :key="lien.name"
        :to="lien.to"
        class="lien-navigation"
        :class="{ actif: lienCourant(lien.name) }"
        :aria-current="lienCourant(lien.name) ? 'page' : undefined"
        :aria-label="lien.label"
        :title="lien.label"
      >
        <svg class="icone-navigation" viewBox="0 0 24 24" aria-hidden="true"><path :d="lien.icon" /></svg>
        <span>{{ lien.label }}</span>
      </RouterLink>
    </nav>

    <div class="pied-navigation">
      <span class="indicateur-marque" aria-hidden="true"></span>
      <span>Votre activité, simplement</span>
    </div>
  </aside>

  <nav class="navigation-mobile" aria-label="Navigation mobile">
    <RouterLink
      v-for="lien in liensPrincipaux"
      :key="lien.name"
      :to="lien.to"
      class="lien-mobile"
      :class="{ actif: lienCourant(lien.name) }"
      :aria-current="lienCourant(lien.name) ? 'page' : undefined"
    >
      <svg class="icone-navigation" viewBox="0 0 24 24" aria-hidden="true"><path :d="lien.icon" /></svg>
      <span>{{ lien.label }}</span>
    </RouterLink>
    <button
      class="lien-mobile bouton-menu-mobile"
      :class="{ actif: !liensPrincipaux.some(lien => lienCourant(lien.name)) }"
      type="button"
      :aria-expanded="menuMobileOuvert"
      aria-controls="menu-modules-mobile"
      :aria-current="!liensPrincipaux.some(lien => lienCourant(lien.name)) ? 'page' : undefined"
      @click="menuMobileOuvert = !menuMobileOuvert"
    >
      <svg class="icone-navigation" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" /></svg>
      <span>Modules</span>
    </button>
  </nav>

  <Transition name="menu-mobile">
    <div v-if="menuMobileOuvert" class="voile-mobile" @click.self="fermerMenu">
      <nav id="menu-modules-mobile" class="panneau-modules" aria-label="Tous les modules">
        <div class="entete-panneau">
          <div><span class="surtitre-panneau">NAVIGATION</span><h2>Tous les modules</h2></div>
          <button class="fermer-panneau" type="button" aria-label="Fermer le menu" @click="fermerMenu">×</button>
        </div>
        <RouterLink
          v-for="lien in liens"
          :key="lien.name"
          :to="lien.to"
          class="lien-panneau"
          :class="{ actif: lienCourant(lien.name) }"
          :aria-current="lienCourant(lien.name) ? 'page' : undefined"
          @click="fermerMenu"
        >
          <svg class="icone-navigation" viewBox="0 0 24 24" aria-hidden="true"><path :d="lien.icon" /></svg>
          <span>{{ lien.label }}</span>
          <svg class="chevron-panneau" viewBox="0 0 24 24" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
        </RouterLink>
      </nav>
    </div>
  </Transition>
</template>

<style scoped>
.navigation-laterale {
  position: sticky;
  top: 0;
  display: flex;
  width: 16rem;
  height: 100vh;
  height: 100dvh;
  flex: 0 0 16rem;
  flex-direction: column;
  padding: 1.4rem 1rem 1rem;
  border-right: 1px solid var(--gf-color-border);
  background: var(--gf-color-surface);
}

.marque {
  display: flex;
  min-height: 3.5rem;
  align-items: center;
  gap: 0.75rem;
  padding: 0.4rem 0.55rem 1.3rem;
  color: var(--gf-color-ink);
  text-decoration: none;
}

.marque-icone {
  display: grid;
  width: 2.6rem;
  height: 2.6rem;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 0.85rem;
  background: var(--gf-color-brand-700);
  color: white;
}

.marque-icone svg { width: 1.45rem; height: 1.45rem; }
.marque-icone path { fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; stroke-width: 1.8; }
.marque-texte { display: flex; min-width: 0; flex-direction: column; line-height: 1.25; }
.marque-texte strong { font-size: 0.98rem; letter-spacing: -0.02em; }
.marque-texte small { margin-top: 0.2rem; color: var(--gf-color-muted); font-size: 0.72rem; }
.titre-navigation { margin: 1rem 0 0.6rem 0.7rem; color: #78857d; font-size: 0.65rem; font-weight: 750; letter-spacing: 0.12em; }
.liste-navigation { display: grid; gap: 0.25rem; }

.lien-navigation {
  display: flex;
  min-height: 2.8rem;
  align-items: center;
  gap: 0.8rem;
  padding: 0.65rem 0.75rem;
  border-radius: var(--gf-radius-sm);
  color: #506057;
  font-size: 0.88rem;
  font-weight: 560;
  text-decoration: none;
  transition: background-color 140ms ease, color 140ms ease;
}

.lien-navigation:hover { background: #f3f7f4; color: var(--gf-color-brand-800); }
.lien-navigation.actif { background: var(--gf-color-brand-100); color: var(--gf-color-brand-800); font-weight: 700; }
.icone-navigation { width: 1.25rem; height: 1.25rem; flex: 0 0 auto; fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; stroke-width: 1.7; }
.pied-navigation { display: flex; align-items: center; gap: 0.55rem; margin-top: auto; padding: 0.9rem 0.65rem 0.3rem; border-top: 1px solid #edf1ee; color: var(--gf-color-muted); font-size: 0.72rem; }
.indicateur-marque { width: 0.5rem; height: 0.5rem; border-radius: 50%; background: var(--gf-color-brand-700); }
.navigation-mobile, .voile-mobile { display: none; }

/* Seuils communs au shell : barre compacte dès 48rem, navigation large dès 64rem. */
@media (min-width: 48rem) and (max-width: 63.999rem) {
  .navigation-laterale { width: 5.1rem; flex-basis: 5.1rem; align-items: center; padding: 1rem 0.55rem; }
  .marque { padding: 0.25rem 0 1.2rem; }
  .marque-texte, .titre-navigation, .lien-navigation > span, .pied-navigation > span:last-child { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; }
  .liste-navigation { width: 100%; }
  .lien-navigation { justify-content: center; padding: 0.7rem 0.4rem; }
  .lien-navigation .icone-navigation { width: 1.35rem; height: 1.35rem; }
  .pied-navigation { justify-content: center; width: 100%; padding-inline: 0; }
}

@media (max-width: 47.999rem) {
  .navigation-laterale { display: none; }
  .navigation-mobile {
    position: fixed;
    z-index: 30;
    right: 0;
    bottom: 0;
    left: 0;
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    min-height: calc(4.2rem + env(safe-area-inset-bottom));
    padding: 0.4rem 0.35rem calc(0.4rem + env(safe-area-inset-bottom));
    border-top: 1px solid var(--gf-color-border);
    background: rgb(255 255 255 / 97%);
    box-shadow: 0 -6px 24px rgb(20 45 30 / 7%);
    backdrop-filter: blur(12px);
  }

  .lien-mobile {
    display: flex;
    min-width: 0;
    min-height: 3.15rem;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 0.18rem;
    padding: 0.25rem 0.1rem;
    border: 0;
    border-radius: 0.65rem;
    background: transparent;
    color: #627168;
    font-size: 0.68rem;
    font-weight: 600;
    line-height: 1.1;
    text-decoration: none;
    cursor: pointer;
  }

  .lien-mobile .icone-navigation { width: 1.2rem; height: 1.2rem; }
  .lien-mobile.actif { background: var(--gf-color-brand-100); color: var(--gf-color-brand-800); }
  .voile-mobile { position: fixed; z-index: 40; inset: 0; display: flex; align-items: flex-end; background: rgb(15 29 20 / 38%); }
  .panneau-modules { width: 100%; max-height: min(82dvh, 42rem); overflow-y: auto; padding: 1rem 1rem calc(1.1rem + env(safe-area-inset-bottom)); border: 1px solid var(--gf-color-border); border-bottom: 0; border-radius: 1.2rem 1.2rem 0 0; background: var(--gf-color-surface); box-shadow: var(--gf-shadow-nav); overscroll-behavior: contain; }
  .entete-panneau { display: flex; align-items: center; justify-content: space-between; gap: 1rem; margin-bottom: 0.65rem; }
  .surtitre-panneau { color: var(--gf-color-brand-700); font-size: 0.65rem; font-weight: 750; letter-spacing: 0.12em; }
  .entete-panneau h2 { margin: 0.15rem 0 0; font-size: 1.2rem; }
  .fermer-panneau { display: grid; width: 2.75rem; height: 2.75rem; place-items: center; border: 1px solid var(--gf-color-border); border-radius: 50%; background: white; color: var(--gf-color-ink); font-size: 1.5rem; cursor: pointer; }
  .lien-panneau { display: flex; min-height: 3.25rem; align-items: center; gap: 0.8rem; padding: 0.65rem 0.7rem; border-radius: 0.65rem; color: #425248; font-weight: 600; text-decoration: none; }
  .lien-panneau.actif { background: var(--gf-color-brand-100); color: var(--gf-color-brand-800); }
  .chevron-panneau { width: 1.1rem; height: 1.1rem; margin-left: auto; fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; stroke-width: 1.8; }
}

.menu-mobile-enter-active, .menu-mobile-leave-active { transition: opacity 150ms ease; }
.menu-mobile-enter-from, .menu-mobile-leave-to { opacity: 0; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { scroll-behavior: auto !important; transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
}
</style>
