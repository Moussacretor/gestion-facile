<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BaseButton from '../components/ui/BaseButton.vue'
import FormField from '../components/ui/FormField.vue'
import { messageErreurApi } from '../services/api'
import { useAuthStore } from '../stores/auth'

defineOptions({ name: 'PageConnexion' })

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const username = ref('')
const password = ref('')
const montrerMotDePasse = ref(false)
const entrepriseChoisie = ref('')
const erreur = ref('')
const identifiantsInvalides = ref(false)

const choisirEntreprise = computed(() => auth.estConnecte && !auth.entrepriseActive && auth.appartenances.length > 0)
const aucunAccesEntreprise = computed(() => auth.estConnecte
  && !auth.estSuperadministrateurPlateforme
  && !auth.entrepriseActive
  && auth.appartenances.length === 0)

async function soumettreConnexion() {
  erreur.value = ''
  identifiantsInvalides.value = false
  try {
    await auth.connecter({ username: username.value.trim(), password: password.value })
    password.value = ''
    if (auth.entrepriseActive) await router.replace({ name: 'accueil' })
    else if (auth.estSuperadministrateurPlateforme) await router.replace({ name: 'plateforme' })
  } catch (cause) {
    identifiantsInvalides.value = cause.response?.status === 401
    erreur.value = identifiantsInvalides.value
      ? 'Identifiant ou mot de passe incorrect.'
      : messageErreurApi(cause)
  }
}

async function ouvrirEntreprise() {
  erreur.value = ''
  try {
    await auth.choisirEntreprise(Number(entrepriseChoisie.value))
    await router.replace({ name: 'accueil' })
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  }
}

async function deconnecter() {
  try {
    await auth.deconnecter()
  } catch {
    // L'identité locale est déjà effacée si le serveur a perdu la session.
  }
}

if (route.query.session === 'expiree') {
  erreur.value = 'Votre session a expiré. Connectez-vous de nouveau.'
}
</script>

<template>
  <section class="connexion-page" aria-labelledby="titre-connexion">
    <div class="connexion-carte">
      <div class="connexion-marque" aria-hidden="true">
        <svg viewBox="0 0 24 24"><path d="M4 19V5m0 14h16M8 15l3-3 3 2 5-6" /></svg>
      </div>
      <p class="connexion-surtitre">GESTION FACILE</p>
      <h1 id="titre-connexion">{{ choisirEntreprise ? 'Choisir une entreprise' : aucunAccesEntreprise ? 'Aucun accès actif' : 'Bienvenue' }}</h1>
      <p class="connexion-introduction">
        {{ choisirEntreprise ? 'Sélectionnez l’espace auquel vous souhaitez accéder.' : aucunAccesEntreprise ? 'Ce compte ne possède aucune appartenance active à une entreprise.' : 'Connectez-vous pour accéder à votre espace de gestion.' }}
      </p>

      <form v-if="!auth.estConnecte" class="connexion-formulaire" @submit.prevent="soumettreConnexion">
        <FormField label="Identifiant ou nom d’utilisateur" required>
          <template #default="champ">
            <input
              v-bind="champ"
              v-model="username"
              autocomplete="username"
              name="username"
              inputmode="text"
              required
              autofocus
            >
          </template>
        </FormField>

        <FormField label="Mot de passe" required>
          <template #default="champ">
            <div class="champ-mot-de-passe">
              <input
                v-bind="champ"
                v-model="password"
                :type="montrerMotDePasse ? 'text' : 'password'"
                autocomplete="current-password"
                name="password"
                required
              >
              <button
                class="bouton-visibilite"
                type="button"
                :aria-label="montrerMotDePasse ? 'Masquer le mot de passe' : 'Afficher le mot de passe'"
                :aria-pressed="montrerMotDePasse"
                @click="montrerMotDePasse = !montrerMotDePasse"
              >{{ montrerMotDePasse ? 'Masquer' : 'Afficher' }}</button>
            </div>
          </template>
        </FormField>

        <p v-if="erreur" class="message-erreur" role="alert">{{ erreur }}</p>
        <BaseButton class="bouton-connexion" type="submit" size="lg" :loading="auth.connexionEnCours" loading-label="Connexion en cours…">
          Se connecter
        </BaseButton>
      </form>

      <form v-else-if="choisirEntreprise" class="connexion-formulaire" @submit.prevent="ouvrirEntreprise">
        <FormField label="Entreprise" required help="Seules vos appartenances actives sont proposées.">
          <template #default="champ">
            <select v-bind="champ" v-model="entrepriseChoisie" required>
              <option disabled value="">Sélectionner une entreprise</option>
              <option v-for="appartenance in auth.appartenances" :key="appartenance.entreprise_id" :value="String(appartenance.entreprise_id)">
                {{ appartenance.entreprise_nom }} — {{ appartenance.role }}
              </option>
            </select>
          </template>
        </FormField>
        <p v-if="erreur" class="message-erreur" role="alert">{{ erreur }}</p>
        <BaseButton class="bouton-connexion" type="submit" size="lg" :loading="auth.connexionEnCours">Continuer</BaseButton>
      </form>

      <div v-else-if="aucunAccesEntreprise" class="message-acces">
        <p>Demandez à l’administrateur de votre entreprise de vérifier votre appartenance.</p>
        <BaseButton variant="secondary" @click="deconnecter">Se déconnecter</BaseButton>
      </div>

      <p v-if="auth.erreurInitialisation && !erreur" class="message-erreur" role="alert">{{ auth.erreurInitialisation }}</p>
      <p class="connexion-securite">Votre connexion est protégée par une session sécurisée.</p>
    </div>
  </section>
</template>

<style scoped>
.connexion-page { display: grid; min-height: calc(100dvh - 8rem); place-items: center; padding: clamp(1rem, 4vw, 3rem); }
.connexion-carte { width: min(100%, 27rem); padding: clamp(1.4rem, 5vw, 2.35rem); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-lg); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-nav); }
.connexion-marque { display: grid; width: 3rem; height: 3rem; place-items: center; border-radius: 0.9rem; background: var(--gf-color-brand-700); color: white; }
.connexion-marque svg { width: 1.65rem; fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; stroke-width: 1.8; }
.connexion-surtitre { margin: 1.4rem 0 0.35rem; color: var(--gf-color-brand-700); font-size: var(--gf-text-xs); font-weight: 750; letter-spacing: 0.12em; }
h1 { margin: 0; font-size: clamp(1.6rem, 5vw, 2rem); letter-spacing: -0.04em; }
.connexion-introduction { margin: 0.55rem 0 1.5rem; color: var(--gf-color-muted); }
.connexion-formulaire { display: grid; gap: 1.1rem; }
.champ-mot-de-passe { position: relative; }
.champ-mot-de-passe input { padding-right: 5.2rem !important; }
.bouton-visibilite { position: absolute; top: 50%; right: 0.55rem; min-height: 2.15rem; padding: 0 0.5rem; transform: translateY(-50%); border: 0; border-radius: var(--gf-radius-sm); background: transparent; color: var(--gf-color-brand-800); font-size: var(--gf-text-xs); font-weight: 700; cursor: pointer; }
.bouton-visibilite:focus-visible { outline: 3px solid var(--gf-color-focus); outline-offset: 1px; }
.bouton-connexion { width: 100%; margin-top: 0.2rem; }
.message-erreur { margin: 0; padding: 0.75rem 0.85rem; border: 1px solid #f0c6c2; border-radius: var(--gf-radius-sm); background: #fff5f4; color: var(--gf-color-danger); font-size: var(--gf-text-sm); }
.message-acces { display: grid; gap: 0.8rem; color: var(--gf-color-muted); }
.message-acces p { margin: 0; }
.connexion-securite { margin: 1.35rem 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-xs); text-align: center; }
@media (max-width: 30rem) { .connexion-page { min-height: calc(100dvh - 5rem); padding: 0.8rem 0.15rem; } .connexion-carte { box-shadow: var(--gf-shadow-sm); } }
</style>
