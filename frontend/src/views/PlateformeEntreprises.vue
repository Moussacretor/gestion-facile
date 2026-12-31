<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { messageErreurApi } from '../services/api'
import {
  creerEntreprisePlateforme,
  creerMembrePlateforme,
  listerEntreprisesPlateforme,
  listerMembresPlateforme,
  modifierEntreprisePlateforme,
  modifierMembrePlateforme,
  rechercherUtilisateursPlateforme,
} from '../services/utilisateurs'
import {
  BaseBadge,
  BaseButton,
  BaseModal,
  ConfirmDialog,
  DataTable,
  FormField,
  PageHeader,
  SearchFilterBar,
  StatePanel,
  Toast,
} from '../components/ui/index.js'

defineOptions({ name: 'AdministrationEntreprisesPlateforme' })

const auth = useAuthStore()
const entreprises = ref([])
const membresEntreprise = ref([])
const membresChargement = ref(false)
const chargement = ref(true)
const traitement = ref(false)
const erreur = ref('')
const filtre = ref('')
const notification = reactive({ show: false, message: '', variant: 'success' })
const creationOuverte = ref(false)
const editionOuverte = ref(false)
const administrateursOuverts = ref(false)
const confirmationOuverte = ref(false)
const entrepriseEditee = ref(null)
const entrepriseAdmins = ref(null)
const actionConfirmee = ref(null)
const messageConfirmation = ref('')
const modeAdministrateur = ref('nouveau')
const rechercheUtilisateur = ref('')
const utilisateursTrouves = ref([])
const utilisateurSelectionne = ref('')
let minuteurRecherche

const nouvelleEntreprise = reactive({
  nom: '',
  username: '',
  email: '',
  first_name: '',
  last_name: '',
  password: '',
})
const edition = reactive({ nom: '', active: true, devise: 'XOF' })
const nouvelAdmin = reactive({ username: '', email: '', first_name: '', last_name: '', password: '' })

const colonnesEntreprises = [
  { key: 'nom', label: 'Entreprise' },
  { key: 'devise', label: 'Devise' },
  { key: 'active', label: 'Statut' },
  { key: 'date_creation', label: 'Créée le' },
  { key: 'actions', label: 'Actions', align: 'right' },
]
const colonnesAdministrateurs = [
  { key: 'username', label: 'Identifiant' },
  { key: 'email', label: 'Email' },
  { key: 'active', label: 'Statut' },
  { key: 'actions', label: 'Accès', align: 'right' },
]
const entreprisesFiltrees = computed(() => {
  const terme = filtre.value.trim().toLocaleLowerCase('fr')
  return terme ? entreprises.value.filter(item => item.nom.toLocaleLowerCase('fr').includes(terme)) : entreprises.value
})
const administrateurs = computed(() => membresEntreprise.value.filter(membre => membre.role === 'ADMINISTRATEUR'))
const utilisateursEligibles = computed(() => utilisateursTrouves.value.filter(item => item.is_active && !item.is_superuser))

function signalerSucces(message) {
  notification.message = message
  notification.variant = 'success'
  notification.show = true
}

async function chargerEntreprises() {
  erreur.value = ''
  chargement.value = true
  try {
    entreprises.value = await listerEntreprisesPlateforme()
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  } finally {
    chargement.value = false
  }
}

function reinitialiserRechercheAdmin() {
  rechercheUtilisateur.value = ''
  utilisateursTrouves.value = []
  utilisateurSelectionne.value = ''
}

async function rechercherComptes() {
  if (minuteurRecherche) clearTimeout(minuteurRecherche)
  const terme = rechercheUtilisateur.value.trim()
  if (terme.length < 2) {
    utilisateursTrouves.value = []
    return
  }
  minuteurRecherche = setTimeout(async () => {
    try {
      utilisateursTrouves.value = await rechercherUtilisateursPlateforme(terme)
    } catch (cause) {
      erreur.value = messageErreurApi(cause)
    }
  }, 250)
}

async function creerEntreprise() {
  erreur.value = ''
  traitement.value = true
  const donnees = {
    nom: nouvelleEntreprise.nom.trim(),
    active: true,
    devise: 'XOF',
  }
  if (modeAdministrateur.value === 'existant') {
    donnees.administrateur_id = Number(utilisateurSelectionne.value)
  } else {
    donnees.nouvel_administrateur = {
      username: nouvelleEntreprise.username.trim(),
      email: nouvelleEntreprise.email.trim(),
      first_name: nouvelleEntreprise.first_name.trim(),
      last_name: nouvelleEntreprise.last_name.trim(),
      password: nouvelleEntreprise.password,
    }
  }

  try {
    const resultat = await creerEntreprisePlateforme(donnees)
    creationOuverte.value = false
    nouvelleEntreprise.password = ''
    reinitialiserRechercheAdmin()
    signalerSucces(`Entreprise « ${resultat.entreprise.nom} » créée avec son administrateur.`)
    await chargerEntreprises()
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  } finally {
    nouvelleEntreprise.password = ''
    traitement.value = false
  }
}

function ouvrirEdition(entreprise) {
  entrepriseEditee.value = entreprise
  Object.assign(edition, { nom: entreprise.nom, active: entreprise.active, devise: entreprise.devise })
  erreur.value = ''
  editionOuverte.value = true
}

function ouvrirAdministrateurs(entreprise) {
  entrepriseAdmins.value = entreprise
  administrateursOuverts.value = true
  erreur.value = ''
  chargerAdministrateurs()
}

async function chargerAdministrateurs() {
  if (!entrepriseAdmins.value) return
  membresChargement.value = true
  try {
    membresEntreprise.value = await listerMembresPlateforme(entrepriseAdmins.value.id)
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  } finally {
    membresChargement.value = false
  }
}

async function creerAdministrateur() {
  if (!entrepriseAdmins.value) return
  erreur.value = ''
  traitement.value = true
  const donnees = { entreprise_id: entrepriseAdmins.value.id, role: 'ADMINISTRATEUR' }
  if (modeAdministrateur.value === 'existant') donnees.utilisateur_id = Number(utilisateurSelectionne.value)
  else {
    donnees.nouvel_utilisateur = {
      username: nouvelAdmin.username.trim(),
      email: nouvelAdmin.email.trim(),
      first_name: nouvelAdmin.first_name.trim(),
      last_name: nouvelAdmin.last_name.trim(),
      password: nouvelAdmin.password,
    }
  }
  try {
    await creerMembrePlateforme(donnees)
    Object.assign(nouvelAdmin, { username: '', email: '', first_name: '', last_name: '', password: '' })
    reinitialiserRechercheAdmin()
    signalerSucces('L’administrateur a été ajouté à cette entreprise.')
    await chargerAdministrateurs()
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  } finally {
    nouvelAdmin.password = ''
    traitement.value = false
  }
}

function demanderConfirmation(message, action) {
  messageConfirmation.value = message
  actionConfirmee.value = action
  confirmationOuverte.value = true
}

function enregistrerEntreprise() {
  if (!entrepriseEditee.value) return
  const donnees = { nom: edition.nom.trim(), active: edition.active, devise: edition.devise }
  const entreprise = entrepriseEditee.value
  const action = () => sauvegarderEntreprise(entreprise.id, donnees)
  if (entreprise.active && !donnees.active) {
    demanderConfirmation(`Désactiver « ${entreprise.nom} » bloquera son accès sans supprimer ses données.`, action)
  } else {
    action()
  }
}

async function sauvegarderEntreprise(id, donnees) {
  traitement.value = true
  erreur.value = ''
  try {
    const entreprise = await modifierEntreprisePlateforme(id, donnees)
    editionOuverte.value = false
    signalerSucces(`Les informations de « ${entreprise.nom} » ont été enregistrées.`)
    await chargerEntreprises()
    await auth.actualiserIdentite()
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
    notification.message = erreur.value
    notification.variant = 'error'
    notification.show = true
  } finally {
    traitement.value = false
  }
}

function demanderChangementStatut(membre) {
  const action = () => changerStatutAdministrateur(membre)
  demanderConfirmation(
    membre.active
      ? `Désactiver l’accès de ${membre.username} à cette entreprise ? Elle doit conserver au moins un administrateur actif.`
      : `Réactiver l’accès de ${membre.username} à cette entreprise ?`,
    action,
  )
}

async function changerStatutAdministrateur(membre) {
  traitement.value = true
  erreur.value = ''
  try {
    await modifierMembrePlateforme(membre.id, { active: !membre.active })
    signalerSucces('Le statut de l’appartenance administrateur a été mis à jour.')
    await chargerAdministrateurs()
    await auth.actualiserIdentite()
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
    notification.message = erreur.value
    notification.variant = 'error'
    notification.show = true
  } finally {
    traitement.value = false
  }
}

async function confirmerAction() {
  const action = actionConfirmee.value
  confirmationOuverte.value = false
  actionConfirmee.value = null
  if (action) await action()
}

watch(modeAdministrateur, reinitialiserRechercheAdmin)
onMounted(chargerEntreprises)
onBeforeUnmount(() => {
  if (minuteurRecherche) clearTimeout(minuteurRecherche)
})
</script>

<template>
  <section class="platform-page">
    <PageHeader
      title="Entreprises de la plateforme"
      description="Administrez les tenants et leurs appartenances sans ouvrir leurs espaces commerciaux."
      eyebrow="Administration plateforme"
    >
      <template #actions><BaseButton icon="plus" @click="creationOuverte = true">Créer une entreprise</BaseButton></template>
    </PageHeader>

    <StatePanel v-if="erreur && !entreprises.length && !chargement" state="error" title="Chargement impossible" :message="erreur" @retry="chargerEntreprises" />
    <template v-else>
      <SearchFilterBar v-model="filtre" placeholder="Rechercher une entreprise…" label="Rechercher une entreprise" />
      <DataTable
        :columns="colonnesEntreprises"
        :rows="entreprisesFiltrees"
        :loading="chargement"
        caption="Entreprises enregistrées sur la plateforme"
        empty-title="Aucune entreprise"
        empty-message="Aucune entreprise ne correspond à votre recherche."
      >
        <template #cell-active="{ value }"><BaseBadge :variant="value ? 'success' : 'neutral'" dot>{{ value ? 'Active' : 'Désactivée' }}</BaseBadge></template>
        <template #cell-date_creation="{ value }">{{ new Date(value).toLocaleDateString('fr-FR') }}</template>
        <template #cell-actions="{ row }">
          <div class="actions-ligne">
            <BaseButton size="sm" variant="secondary" @click="ouvrirAdministrateurs(row)">Administrateurs</BaseButton>
            <BaseButton size="sm" variant="ghost" @click="ouvrirEdition(row)">Modifier</BaseButton>
          </div>
        </template>
      </DataTable>
    </template>

    <BaseModal v-model:open="creationOuverte" title="Créer une entreprise" description="Un administrateur initial sera associé dans la même opération backend." size="lg">
      <form id="form-nouvelle-entreprise" class="platform-form" @submit.prevent="creerEntreprise">
        <FormField label="Nom de l’entreprise" required><template #default="champ"><input v-bind="champ" v-model="nouvelleEntreprise.nom" required></template></FormField>
        <p class="devise-info">Devise appliquée par l’API : XOF (franc CFA BCEAO).</p>
        <fieldset class="choix-admin">
          <legend>Premier administrateur</legend>
          <label><input v-model="modeAdministrateur" type="radio" value="nouveau"> Créer un compte dédié</label>
          <label><input v-model="modeAdministrateur" type="radio" value="existant"> Utiliser un compte actif existant</label>
        </fieldset>
        <template v-if="modeAdministrateur === 'existant'">
          <FormField label="Rechercher un compte" required help="La plateforme renvoie les comptes correspondants; les comptes désactivés et superadministrateurs ne sont pas sélectionnables.">
            <template #default="champ"><input v-bind="champ" v-model="rechercheUtilisateur" autocomplete="off" @input="rechercherComptes"></template>
          </FormField>
          <FormField label="Compte administrateur" required>
            <template #default="champ">
              <select v-bind="champ" v-model="utilisateurSelectionne" required>
                <option disabled value="">Sélectionner un compte</option>
                <option v-for="utilisateur in utilisateursEligibles" :key="utilisateur.id" :value="String(utilisateur.id)">
                  {{ utilisateur.username }}{{ utilisateur.email ? ` — ${utilisateur.email}` : '' }}
                </option>
              </select>
            </template>
          </FormField>
        </template>
        <template v-else>
          <div class="platform-form-grid">
            <FormField label="Nom d’utilisateur" required><template #default="champ"><input v-bind="champ" v-model="nouvelleEntreprise.username" autocomplete="off" required></template></FormField>
            <FormField label="Adresse email"><template #default="champ"><input v-bind="champ" v-model="nouvelleEntreprise.email" type="email"></template></FormField>
            <FormField label="Prénom"><template #default="champ"><input v-bind="champ" v-model="nouvelleEntreprise.first_name"></template></FormField>
            <FormField label="Nom"><template #default="champ"><input v-bind="champ" v-model="nouvelleEntreprise.last_name"></template></FormField>
          </div>
          <FormField label="Mot de passe initial" required help="Validé par les règles de mot de passe Django."><template #default="champ"><input v-bind="champ" v-model="nouvelleEntreprise.password" type="password" autocomplete="new-password" required></template></FormField>
        </template>
        <p v-if="erreur" class="inline-error" role="alert">{{ erreur }}</p>
      </form>
      <template #footer>
        <BaseButton variant="secondary" :disabled="traitement" @click="creationOuverte = false">Annuler</BaseButton>
        <BaseButton type="submit" form="form-nouvelle-entreprise" :loading="traitement" loading-label="Création…">Créer l’entreprise</BaseButton>
      </template>
    </BaseModal>

    <BaseModal v-if="entrepriseEditee" v-model:open="editionOuverte" title="Modifier l’entreprise" :description="entrepriseEditee.nom" size="md">
      <form id="form-edition-entreprise" class="platform-form" @submit.prevent="enregistrerEntreprise">
        <FormField label="Nom de l’entreprise" required><template #default="champ"><input v-bind="champ" v-model="edition.nom" required></template></FormField>
        <FormField label="Devise" required><template #default="champ"><select v-bind="champ" v-model="edition.devise"><option value="XOF">XOF — Franc CFA BCEAO</option></select></template></FormField>
        <FormField label="Statut" required><template #default="champ"><select v-bind="champ" v-model="edition.active"><option :value="true">Active</option><option :value="false">Désactivée</option></select></template></FormField>
        <p v-if="erreur" class="inline-error" role="alert">{{ erreur }}</p>
      </form>
      <template #footer>
        <BaseButton variant="secondary" :disabled="traitement" @click="editionOuverte = false">Annuler</BaseButton>
        <BaseButton type="submit" form="form-edition-entreprise" :disabled="traitement">Enregistrer</BaseButton>
      </template>
    </BaseModal>

    <BaseModal v-if="entrepriseAdmins" v-model:open="administrateursOuverts" title="Administrateurs d’entreprise" :description="entrepriseAdmins.nom" size="lg">
      <div class="admin-layout">
        <DataTable
          :columns="colonnesAdministrateurs"
          :rows="administrateurs"
          :loading="membresChargement"
          caption="Appartenances administrateur de cette entreprise"
          empty-title="Aucun administrateur actif ou historique"
          empty-message="Ajoutez un administrateur à cette entreprise."
        >
          <template #cell-active="{ value }"><BaseBadge :variant="value ? 'success' : 'neutral'" dot>{{ value ? 'Actif' : 'Inactif' }}</BaseBadge></template>
          <template #cell-actions="{ row }"><BaseButton size="sm" variant="secondary" :disabled="traitement" @click="demanderChangementStatut(row)">{{ row.active ? 'Désactiver' : 'Réactiver' }}</BaseButton></template>
        </DataTable>

        <form class="admin-form" @submit.prevent="creerAdministrateur">
          <h3>Ajouter un administrateur</h3>
          <fieldset class="choix-admin compact">
            <label><input v-model="modeAdministrateur" type="radio" value="nouveau"> Nouveau compte</label>
            <label><input v-model="modeAdministrateur" type="radio" value="existant"> Compte existant</label>
          </fieldset>
          <template v-if="modeAdministrateur === 'existant'">
            <FormField label="Rechercher un compte actif" required><template #default="champ"><input v-bind="champ" v-model="rechercheUtilisateur" @input="rechercherComptes"></template></FormField>
            <FormField label="Compte à rattacher" required><template #default="champ"><select v-bind="champ" v-model="utilisateurSelectionne" required><option disabled value="">Sélectionner un compte</option><option v-for="utilisateur in utilisateursEligibles" :key="utilisateur.id" :value="String(utilisateur.id)">{{ utilisateur.username }}{{ utilisateur.email ? ` — ${utilisateur.email}` : '' }}</option></select></template></FormField>
          </template>
          <template v-else>
            <FormField label="Nom d’utilisateur" required><template #default="champ"><input v-bind="champ" v-model="nouvelAdmin.username" required></template></FormField>
            <FormField label="Email"><template #default="champ"><input v-bind="champ" v-model="nouvelAdmin.email" type="email"></template></FormField>
            <div class="platform-form-grid"><FormField label="Prénom"><template #default="champ"><input v-bind="champ" v-model="nouvelAdmin.first_name"></template></FormField><FormField label="Nom"><template #default="champ"><input v-bind="champ" v-model="nouvelAdmin.last_name"></template></FormField></div>
            <FormField label="Mot de passe initial" required><template #default="champ"><input v-bind="champ" v-model="nouvelAdmin.password" type="password" autocomplete="new-password" required></template></FormField>
          </template>
          <p v-if="erreur" class="inline-error" role="alert">{{ erreur }}</p>
          <BaseButton type="submit" :loading="traitement" loading-label="Ajout…">Ajouter l’administrateur</BaseButton>
        </form>
      </div>
      <template #footer><BaseButton variant="secondary" @click="administrateursOuverts = false">Fermer</BaseButton></template>
    </BaseModal>

    <ConfirmDialog
      v-model:open="confirmationOuverte"
      title="Confirmer l’opération plateforme ?"
      :message="messageConfirmation"
      confirm-label="Confirmer"
      destructive
      :loading="traitement"
      @confirm="confirmerAction"
    />
    <Toast :show="notification.show" :message="notification.message" :variant="notification.variant" @dismiss="notification.show = false" />
  </section>
</template>

<style scoped>
.platform-page { display: grid; gap: 1rem; }
.actions-ligne { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 0.4rem; }
.platform-form, .admin-form { display: grid; gap: 0.9rem; }
.platform-form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.8rem; }
.devise-info { margin: 0; padding: 0.65rem 0.8rem; border-radius: var(--gf-radius-sm); background: #f1f8f3; color: var(--gf-color-brand-800); font-size: var(--gf-text-sm); }
.choix-admin { display: flex; flex-wrap: wrap; gap: 0.6rem 1rem; margin: 0; padding: 0.85rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); }
.choix-admin legend { padding: 0 0.3rem; color: var(--gf-color-ink); font-size: var(--gf-text-sm); font-weight: 650; }
.choix-admin label { display: inline-flex; align-items: center; gap: 0.35rem; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.admin-layout { display: grid; gap: 1.2rem; }
.admin-form { padding: 1rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: #fafcfb; }
.admin-form h3 { margin: 0; color: var(--gf-color-ink); font-size: var(--gf-text-md); }
.inline-error { margin: 0; color: var(--gf-color-danger); font-size: var(--gf-text-sm); }
@media (max-width: 38rem) { .platform-form-grid { grid-template-columns: 1fr; } .actions-ligne { justify-content: flex-start; } }
</style>
