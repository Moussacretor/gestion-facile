<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { messageErreurApi } from '../services/api'
import {
  creerMembreEntreprise,
  listerMembresEntreprise,
  modifierMembreEntreprise,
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

defineOptions({ name: 'GestionMembresEntreprise' })

const router = useRouter()
const auth = useAuthStore()
const membres = ref([])
const recherche = ref('')
const chargement = ref(true)
const enregistrement = ref(false)
const erreur = ref('')
const notification = reactive({ show: false, message: '', variant: 'success' })
const formulaireOuvert = ref(false)
const editionOuverte = ref(false)
const confirmationOuverte = ref(false)
const membreEdite = ref(null)
const modificationEnAttente = ref(null)

const nouveauMembre = reactive({ username: '', email: '', first_name: '', last_name: '', password: '', role: 'VENDEUR' })
const edition = reactive({ role: '', active: true })
const colonnes = [
  { key: 'username', label: 'Identifiant' },
  { key: 'email', label: 'Email' },
  { key: 'role', label: 'Rôle' },
  { key: 'active', label: 'Statut' },
  { key: 'actions', label: 'Actions', align: 'right' },
]

const membresFiltres = computed(() => {
  const terme = recherche.value.trim().toLocaleLowerCase('fr')
  if (!terme) return membres.value
  return membres.value.filter(membre => [membre.username, membre.email, membre.role]
    .some(valeur => String(valeur || '').toLocaleLowerCase('fr').includes(terme)))
})

async function chargerMembres() {
  chargement.value = true
  erreur.value = ''
  try {
    membres.value = await listerMembresEntreprise()
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  } finally {
    chargement.value = false
  }
}

function reinitialiserCreation() {
  Object.assign(nouveauMembre, { username: '', email: '', first_name: '', last_name: '', password: '', role: 'VENDEUR' })
}

async function creerMembre() {
  erreur.value = ''
  enregistrement.value = true
  try {
    // L'entreprise n'est pas fournie par le client : Django la déduit de la session active.
    await creerMembreEntreprise({
      role: nouveauMembre.role,
      nouvel_utilisateur: {
        username: nouveauMembre.username.trim(),
        email: nouveauMembre.email.trim(),
        first_name: nouveauMembre.first_name.trim(),
        last_name: nouveauMembre.last_name.trim(),
        password: nouveauMembre.password,
      },
    })
    formulaireOuvert.value = false
    reinitialiserCreation()
    notification.message = 'Le membre a été ajouté à cette entreprise.'
    notification.variant = 'success'
    notification.show = true
    await chargerMembres()
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  } finally {
    // Le secret reste uniquement le temps de la requête, jamais dans le navigateur persistant.
    nouveauMembre.password = ''
    enregistrement.value = false
  }
}

function ouvrirEdition(membre) {
  membreEdite.value = membre
  Object.assign(edition, { role: membre.role, active: membre.active })
  erreur.value = ''
  editionOuverte.value = true
}

function estModifiable(membre) {
  return membre.role !== 'ADMINISTRATEUR' || membre.utilisateur_id === auth.identite?.id
}

function demanderModification() {
  if (!membreEdite.value) return
  const modifications = { active: edition.active }
  if (edition.role !== membreEdite.value.role) modifications.role = edition.role
  if (modifications.active === membreEdite.value.active && !modifications.role) {
    editionOuverte.value = false
    return
  }
  modificationEnAttente.value = modifications
  confirmationOuverte.value = true
}

async function confirmerModification() {
  if (!membreEdite.value || !modificationEnAttente.value) return
  enregistrement.value = true
  erreur.value = ''
  try {
    await modifierMembreEntreprise(membreEdite.value.id, modificationEnAttente.value)
    editionOuverte.value = false
    confirmationOuverte.value = false
    notification.message = 'Les droits du membre ont été mis à jour.'
    notification.variant = 'success'
    notification.show = true
    await chargerMembres()

    // Une modification de sa propre appartenance doit être reflétée immédiatement dans l'interface.
    const identite = await auth.actualiserIdentite()
    if (!identite.entreprise_active) await router.replace({ name: 'connexion' })
    else if (identite.entreprise_active.role !== 'ADMINISTRATEUR') await router.replace({ name: 'accueil' })
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
    notification.message = erreur.value
    notification.variant = 'error'
    notification.show = true
    confirmationOuverte.value = false
  } finally {
    enregistrement.value = false
    modificationEnAttente.value = null
  }
}

onMounted(chargerMembres)
</script>

<template>
  <section class="members-page">
    <PageHeader
      title="Membres de l’entreprise"
      description="Gérez les accès de votre entreprise active. Les rôles administrateur restent gérés par la plateforme."
      eyebrow="Administration d’entreprise"
    >
      <template #actions><BaseButton icon="plus" @click="formulaireOuvert = true">Ajouter un membre</BaseButton></template>
    </PageHeader>

    <StatePanel v-if="erreur && !membres.length && !chargement" state="error" title="Chargement impossible" :message="erreur" @retry="chargerMembres" />
    <template v-else>
      <SearchFilterBar v-model="recherche" placeholder="Rechercher par identifiant, email ou rôle…" label="Rechercher un membre" />
      <DataTable
        :columns="colonnes"
        :rows="membresFiltres"
        :loading="chargement"
        caption="Membres de l’entreprise active"
        empty-title="Aucun membre trouvé"
        empty-message="Ajoutez un membre ou modifiez votre recherche."
      >
        <template #cell-role="{ row, value }">
          <BaseBadge :variant="value === 'ADMINISTRATEUR' ? 'info' : 'neutral'">{{ value }}</BaseBadge>
          <small v-if="row.utilisateur_id === auth.identite?.id" class="vous-label">Vous</small>
        </template>
        <template #cell-active="{ value }">
          <BaseBadge :variant="value ? 'success' : 'neutral'" dot>{{ value ? 'Actif' : 'Inactif' }}</BaseBadge>
        </template>
        <template #cell-actions="{ row }">
          <BaseButton v-if="estModifiable(row)" size="sm" variant="secondary" @click="ouvrirEdition(row)">Gérer</BaseButton>
          <span v-else class="action-protegee">Géré par la plateforme</span>
        </template>
      </DataTable>
    </template>

    <BaseModal v-model:open="formulaireOuvert" title="Ajouter un membre" description="Un nouveau compte Django sera créé et rattaché à cette entreprise." size="md">
      <form id="form-nouveau-membre" class="member-form" @submit.prevent="creerMembre">
        <FormField label="Nom d’utilisateur" required><template #default="champ"><input v-bind="champ" v-model="nouveauMembre.username" autocomplete="off" required></template></FormField>
        <FormField label="Adresse email"><template #default="champ"><input v-bind="champ" v-model="nouveauMembre.email" type="email" autocomplete="email"></template></FormField>
        <div class="member-form-grid">
          <FormField label="Prénom"><template #default="champ"><input v-bind="champ" v-model="nouveauMembre.first_name" autocomplete="given-name"></template></FormField>
          <FormField label="Nom"><template #default="champ"><input v-bind="champ" v-model="nouveauMembre.last_name" autocomplete="family-name"></template></FormField>
        </div>
        <FormField label="Mot de passe initial" required help="Le backend applique les règles de mot de passe Django."><template #default="champ"><input v-bind="champ" v-model="nouveauMembre.password" type="password" autocomplete="new-password" required></template></FormField>
        <FormField label="Rôle dans cette entreprise" required>
          <template #default="champ"><select v-bind="champ" v-model="nouveauMembre.role"><option value="VENDEUR">Vendeur</option><option value="GERANT">Gérant</option></select></template>
        </FormField>
        <p v-if="erreur" class="inline-error" role="alert">{{ erreur }}</p>
      </form>
      <template #footer>
        <BaseButton variant="secondary" :disabled="enregistrement" @click="formulaireOuvert = false">Annuler</BaseButton>
        <BaseButton type="submit" form="form-nouveau-membre" :loading="enregistrement" loading-label="Création…">Créer le membre</BaseButton>
      </template>
    </BaseModal>

    <BaseModal v-if="membreEdite" v-model:open="editionOuverte" title="Gérer l’appartenance" :description="membreEdite.username" size="sm">
      <form id="form-edition-membre" class="member-form" @submit.prevent="demanderModification">
        <FormField label="Rôle dans cette entreprise" required>
          <template #default="champ">
            <select v-bind="champ" v-model="edition.role">
              <option v-if="membreEdite.role === 'ADMINISTRATEUR'" value="ADMINISTRATEUR">Administrateur (actuel)</option>
              <option value="GERANT">Gérant</option>
              <option value="VENDEUR">Vendeur</option>
            </select>
          </template>
        </FormField>
        <FormField label="Statut" required><template #default="champ"><select v-bind="champ" v-model="edition.active"><option :value="true">Actif</option><option :value="false">Inactif</option></select></template></FormField>
        <p v-if="erreur" class="inline-error" role="alert">{{ erreur }}</p>
        <p class="note-metier">L’entreprise doit conserver au moins un administrateur actif. Django refusera une modification qui enfreint cette règle.</p>
      </form>
      <template #footer>
        <BaseButton variant="secondary" :disabled="enregistrement" @click="editionOuverte = false">Annuler</BaseButton>
        <BaseButton type="submit" form="form-edition-membre" :disabled="enregistrement">Enregistrer</BaseButton>
      </template>
    </BaseModal>

    <ConfirmDialog
      v-model:open="confirmationOuverte"
      title="Confirmer le changement d’accès ?"
      :message="modificationEnAttente?.active === false ? 'Ce membre perdra immédiatement son accès à l’entreprise.' : 'Le rôle ou le statut de cette appartenance sera modifié.'"
      confirm-label="Confirmer"
      :loading="enregistrement"
      @confirm="confirmerModification"
    />
    <Toast :show="notification.show" :message="notification.message" :variant="notification.variant" @dismiss="notification.show = false" />
  </section>
</template>

<style scoped>
.members-page { display: grid; gap: 1rem; }
.member-form { display: grid; gap: 1rem; }
.member-form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.8rem; }
.vous-label { display: block; margin-top: 0.25rem; color: var(--gf-color-muted); font-size: var(--gf-text-xs); }
.action-protegee { color: var(--gf-color-muted); font-size: var(--gf-text-xs); }
.note-metier { margin: 0; color: var(--gf-color-muted); font-size: var(--gf-text-xs); line-height: 1.5; }
.inline-error { margin: 0; color: var(--gf-color-danger); font-size: var(--gf-text-sm); }
@media (max-width: 36rem) { .member-form-grid { grid-template-columns: 1fr; } }
</style>
