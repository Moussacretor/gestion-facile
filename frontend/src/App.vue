<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Navigation from './components/Navigation.vue'
import { useAuthStore } from './stores/auth'

defineOptions({ name: 'ApplicationGestionFacile' })

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const deconnexionEnCours = ref(false)
const nomUtilisateur = computed(() => {
  const nomComplet = [auth.identite?.first_name, auth.identite?.last_name].filter(Boolean).join(' ')
  return nomComplet || auth.identite?.username || ''
})

async function deconnecter() {
  deconnexionEnCours.value = true
  try {
    await auth.deconnecter()
  } catch {
    // La session locale est effacée même si le serveur n'est plus joignable.
  } finally {
    deconnexionEnCours.value = false
    await router.replace({ name: 'connexion' })
  }
}

function sessionExpiree() {
  auth.effacerIdentite()
  router.replace({ name: 'connexion', query: { session: 'expiree' } })
}

onMounted(() => window.addEventListener('gestion-facile:session-expiree', sessionExpiree))
onBeforeUnmount(() => window.removeEventListener('gestion-facile:session-expiree', sessionExpiree))
</script>

<template>
  <div class="application-shell">
    <Navigation v-if="route.name !== 'connexion'" />

    <div class="zone-application">
      <header v-if="route.name !== 'connexion'" class="barre-superieure">
        <RouterLink class="identite-page" to="/" aria-label="Gestion Facile, accueil">
          <span class="marque-mobile" aria-hidden="true">
            <svg viewBox="0 0 24 24"><path d="M4 19V5m0 14h16M8 15l3-3 3 2 5-6" /></svg>
          </span>
          <div>
            <strong>Gestion Facile</strong>
            <span class="surtitre-page">Gestion commerciale</span>
          </div>
        </RouterLink>

        <div class="contexte-connecte" aria-label="Compte connecté et entreprise active">
          <span class="pastille-espace" aria-hidden="true"></span>
          <span class="identite-connectee">
            <strong>{{ nomUtilisateur }}</strong>
            <small v-if="auth.entrepriseActive">{{ auth.entrepriseActive.entreprise_nom }} · {{ auth.roleActif }}</small>
            <small v-else-if="auth.estSuperadministrateurPlateforme">Administration plateforme</small>
          </span>
          <button class="bouton-deconnexion" type="button" :disabled="deconnexionEnCours" @click="deconnecter">
            {{ deconnexionEnCours ? 'Déconnexion…' : 'Se déconnecter' }}
          </button>
        </div>
      </header>

      <main id="contenu-principal" class="contenu-principal" :class="{ 'contenu-connexion': route.name === 'connexion' }" tabindex="-1">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<style scoped>
.application-shell {
  display: flex;
  min-height: 100vh;
  min-height: 100dvh;
  background: var(--gf-color-canvas);
}

.zone-application { display: flex; min-width: 0; min-height: 100vh; min-height: 100dvh; flex: 1; flex-direction: column; }
.barre-superieure { position: sticky; z-index: 20; top: 0; display: flex; min-height: 5.25rem; align-items: center; justify-content: space-between; gap: 1.5rem; padding: 0.85rem clamp(1.25rem, 3vw, 2.75rem); border-bottom: 1px solid var(--gf-color-border); background: rgb(255 255 255 / 94%); box-shadow: 0 1px 2px rgb(20 45 30 / 3%); backdrop-filter: blur(14px); }
.identite-page { display: flex; min-width: 0; align-items: center; gap: 0.8rem; color: var(--gf-color-ink); text-decoration: none; }
.identite-page > div { display: flex; min-width: 0; flex-direction: column; line-height: 1.25; }
.identite-page strong { font-size: 1rem; font-weight: 730; letter-spacing: -0.025em; }
.surtitre-page { margin-top: 0.18rem; color: var(--gf-color-muted); font-size: 0.72rem; }
.marque-mobile { display: none; width: 2.4rem; height: 2.4rem; flex: 0 0 auto; place-items: center; border-radius: 0.75rem; background: var(--gf-color-brand-700); color: white; }
.marque-mobile svg { width: 1.35rem; height: 1.35rem; fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; stroke-width: 1.8; }
.contexte-connecte { display: flex; min-width: 0; flex: 0 1 auto; align-items: center; gap: 0.65rem; color: var(--gf-color-muted); font-size: 0.8rem; }
.identite-connectee { display: flex; min-width: 0; flex-direction: column; line-height: 1.25; }
.identite-connectee strong { overflow: hidden; color: var(--gf-color-ink); font-size: 0.82rem; text-overflow: ellipsis; white-space: nowrap; }
.identite-connectee small { overflow: hidden; max-width: 19rem; margin-top: 0.15rem; font-size: 0.68rem; text-overflow: ellipsis; white-space: nowrap; }
.bouton-deconnexion { min-height: 2.6rem; padding: 0.45rem 0.75rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); background: white; color: var(--gf-color-ink); font-size: var(--gf-text-xs); font-weight: 650; cursor: pointer; }
.bouton-deconnexion:hover:not(:disabled) { border-color: var(--gf-color-brand-700); color: var(--gf-color-brand-800); }
.bouton-deconnexion:disabled { opacity: 0.6; cursor: wait; }
.pastille-espace { width: 0.5rem; height: 0.5rem; border-radius: 50%; background: var(--gf-color-brand-700); }
.contenu-principal { width: 100%; max-width: 100rem; min-width: 0; flex: 1; margin-inline: auto; padding: 1.5rem clamp(1.25rem, 3vw, 2.75rem) 2rem; }
.contenu-connexion { display: grid; max-width: 100%; align-items: center; padding: 1rem; }
.contenu-principal:focus { outline: none; }
.contenu-principal:focus-visible { outline: 3px solid var(--gf-color-focus); outline-offset: -4px; }

@media (min-width: 64rem) {
  .contenu-principal { padding-top: 1.75rem; }
}

@media (min-width: 48rem) and (max-width: 63.999rem) {
  .barre-superieure { min-height: 4.75rem; }
  .contenu-principal { padding-inline: 1.35rem; }
}

@media (max-width: 47.999rem) {
  .barre-superieure { position: relative; min-height: 4.35rem; gap: 0.75rem; padding: 0.65rem 1rem; }
  .marque-mobile { display: grid; }
  .surtitre-page { display: none; }
  .contexte-connecte { max-width: 65%; gap: 0.45rem; }
  .identite-connectee { max-width: 7rem; text-align: right; }
  .identite-connectee small { max-width: 7rem; }
  .bouton-deconnexion { min-height: 2.5rem; padding-inline: 0.5rem; }
  .contenu-principal { padding: 1rem 0.85rem calc(5.5rem + env(safe-area-inset-bottom)); }
  .contenu-connexion { padding: 0.7rem 0.85rem calc(1rem + env(safe-area-inset-bottom)); }
}

@media (max-width: 22.5rem) {
  .identite-connectee { display: none; }
  .contenu-principal { padding-inline: 0.65rem; }
}
</style>
