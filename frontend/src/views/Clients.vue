<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import api, { messageErreurApi } from '../services/api'
import { creerClient, listerClients, modifierClient, obtenirClient } from '../services/partenaires'
import {
  BaseBadge,
  BaseButton,
  BaseModal,
  DataTable,
  FormField,
  PageHeader,
  SearchFilterBar,
  StatePanel,
  StatCard,
  Toast,
} from '../components/ui/index.js'

defineOptions({ name: 'GestionClients' })

const auth = useAuthStore()
const clients = ref([])
const recherche = ref('')
const filtreContact = ref('tous')
const chargement = ref(true)
const enregistrement = ref(false)
const detailChargement = ref(false)
const erreur = ref('')
const erreurHistorique = ref('')
const notification = reactive({ show: false, message: '', variant: 'success' })
const formulaireOuvert = ref(false)
const detailsOuverts = ref(false)
const clientEdite = ref(null)
const clientDetail = ref(null)
const historiqueVentes = ref([])
const compteurRequete = ref(0)
let minuteurRecherche

const formulaire = reactive({ nom: '', telephone: '', email: '', adresse: '' })
const colonnes = [
  { key: 'nom', label: 'Client' },
  { key: 'telephone', label: 'Téléphone' },
  { key: 'email', label: 'Email' },
  { key: 'adresse', label: 'Adresse' },
  { key: 'actions', label: 'Actions', align: 'right' },
]

const clientsFiltres = computed(() => clients.value.filter(client => {
  const avecContact = Boolean(client.telephone || client.email)
  return filtreContact.value === 'tous'
    || (filtreContact.value === 'contact' && avecContact)
    || (filtreContact.value === 'sans-contact' && !avecContact)
}))
const totalResteVisible = computed(() => historiqueVentes.value.reduce((total, vente) => total + Number(vente.reste_a_payer || 0), 0))
const formaterMontant = valeur => Number(valeur || 0).toLocaleString('fr-FR', { maximumFractionDigits: 0 })

async function chargerClients(terme = recherche.value) {
  const requeteCourante = ++compteurRequete.value
  chargement.value = true
  erreur.value = ''
  try {
    const resultat = await listerClients(terme.trim())
    if (requeteCourante === compteurRequete.value) clients.value = Array.isArray(resultat) ? resultat : []
  } catch (cause) {
    if (requeteCourante === compteurRequete.value) erreur.value = messageErreurApi(cause)
  } finally {
    if (requeteCourante === compteurRequete.value) chargement.value = false
  }
}

function ouvrirCreation() {
  clientEdite.value = null
  Object.assign(formulaire, { nom: '', telephone: '', email: '', adresse: '' })
  erreur.value = ''
  formulaireOuvert.value = true
}

function ouvrirModification(client) {
  clientEdite.value = client
  Object.assign(formulaire, {
    nom: client.nom || '',
    telephone: client.telephone || '',
    email: client.email || '',
    adresse: client.adresse || '',
  })
  erreur.value = ''
  formulaireOuvert.value = true
}

async function enregistrerClient() {
  erreur.value = ''
  enregistrement.value = true
  const donnees = {
    nom: formulaire.nom.trim(),
    telephone: formulaire.telephone.trim(),
    email: formulaire.email.trim(),
    adresse: formulaire.adresse.trim(),
  }
  try {
    if (clientEdite.value) await modifierClient(clientEdite.value.id, donnees)
    else await creerClient(donnees)
    formulaireOuvert.value = false
    notification.message = clientEdite.value ? 'Les informations du client ont été mises à jour.' : 'Le client a été ajouté.'
    notification.variant = 'success'
    notification.show = true
    await chargerClients()
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  } finally {
    enregistrement.value = false
  }
}

async function ouvrirDetails(client) {
  detailsOuverts.value = true
  detailChargement.value = true
  erreurHistorique.value = ''
  historiqueVentes.value = []
  try {
    clientDetail.value = await obtenirClient(client.id)
    try {
      const reponse = await api.get('ventes/')
      const ventes = reponse.data?.results ?? reponse.data
      historiqueVentes.value = Array.isArray(ventes)
        ? ventes.filter(vente => Number(vente.client) === Number(client.id))
        : []
    } catch (cause) {
      erreurHistorique.value = messageErreurApi(cause)
    }
  } catch (cause) {
    detailsOuverts.value = false
    notification.message = messageErreurApi(cause)
    notification.variant = 'error'
    notification.show = true
  } finally {
    detailChargement.value = false
  }
}

watch(recherche, () => {
  if (minuteurRecherche) clearTimeout(minuteurRecherche)
  minuteurRecherche = setTimeout(() => chargerClients(), 250)
})
onMounted(chargerClients)
onBeforeUnmount(() => {
  if (minuteurRecherche) clearTimeout(minuteurRecherche)
})
</script>

<template>
  <section class="directory-page">
    <PageHeader title="Clients" eyebrow="Relation commerciale" description="Retrouvez les clients de votre entreprise et consultez les ventes visibles selon vos permissions.">
      <template #actions><BaseButton icon="plus" @click="ouvrirCreation">Ajouter un client</BaseButton></template>
    </PageHeader>

    <div class="directory-stats"><StatCard title="Clients affichés" :value="clientsFiltres.length" icon="user" :loading="chargement" description="Résultat de la recherche courante" /></div>
    <StatePanel v-if="erreur && !clients.length && !chargement" state="error" title="Clients indisponibles" :message="erreur" @retry="chargerClients" />
    <template v-else>
      <SearchFilterBar v-model="recherche" placeholder="Nom, téléphone ou email…" label="Rechercher un client" :loading="chargement">
        <template #filters="{ disabled }">
          <label class="filtre-contact">Coordonnées
            <select v-model="filtreContact" :disabled="disabled" aria-label="Filtrer les clients selon leurs coordonnées">
              <option value="tous">Tous</option><option value="contact">Avec téléphone ou email</option><option value="sans-contact">Sans coordonnées</option>
            </select>
          </label>
        </template>
      </SearchFilterBar>

      <DataTable :columns="colonnes" :rows="clientsFiltres" :loading="chargement" caption="Clients de l’entreprise active" empty-title="Aucun client trouvé" empty-message="Ajoutez un client ou modifiez votre recherche.">
        <template #cell-nom="{ row }"><strong>{{ row.nom }}</strong></template>
        <template #cell-actions="{ row }"><div class="row-actions"><BaseButton size="sm" variant="secondary" @click="ouvrirDetails(row)">Détails</BaseButton><BaseButton size="sm" variant="ghost" icon="edit" @click="ouvrirModification(row)">Modifier</BaseButton></div></template>
      </DataTable>
      <p v-if="auth.roleActif === 'VENDEUR'" class="scope-note">L’historique des ventes reflète les ventes que l’API autorise votre rôle à consulter.</p>
    </template>

    <BaseModal v-model:open="formulaireOuvert" :title="clientEdite ? 'Modifier le client' : 'Ajouter un client'" description="Ces informations alimentent la sélection client des ventes." size="md">
      <form id="form-client" class="directory-form" @submit.prevent="enregistrerClient">
        <FormField label="Nom ou raison sociale" required><template #default="champ"><input v-bind="champ" v-model="formulaire.nom" autocomplete="organization" required></template></FormField>
        <FormField label="Téléphone"><template #default="champ"><input v-bind="champ" v-model="formulaire.telephone" type="tel" autocomplete="tel"></template></FormField>
        <FormField label="Email"><template #default="champ"><input v-bind="champ" v-model="formulaire.email" type="email" autocomplete="email"></template></FormField>
        <FormField label="Adresse"><template #default="champ"><textarea v-bind="champ" v-model="formulaire.adresse" rows="3" autocomplete="street-address"></textarea></template></FormField>
        <p v-if="erreur" class="inline-error" role="alert">{{ erreur }}</p>
      </form>
      <template #footer><BaseButton variant="secondary" :disabled="enregistrement" @click="formulaireOuvert = false">Annuler</BaseButton><BaseButton type="submit" form="form-client" :loading="enregistrement" loading-label="Enregistrement…">{{ clientEdite ? 'Enregistrer' : 'Créer le client' }}</BaseButton></template>
    </BaseModal>

    <BaseModal v-model:open="detailsOuverts" title="Détail du client" :description="clientDetail?.nom || ''" size="lg">
      <StatePanel v-if="detailChargement" state="loading" message="Chargement du client et de ses ventes visibles…" />
      <template v-else-if="clientDetail">
        <dl class="detail-grid"><div><dt>Téléphone</dt><dd>{{ clientDetail.telephone || 'Non renseigné' }}</dd></div><div><dt>Email</dt><dd>{{ clientDetail.email || 'Non renseigné' }}</dd></div><div class="detail-wide"><dt>Adresse</dt><dd>{{ clientDetail.adresse || 'Non renseignée' }}</dd></div></dl>
        <div class="history-heading"><h3>Historique des ventes visibles</h3><BaseBadge variant="info">{{ historiqueVentes.length }} vente(s)</BaseBadge></div>
        <p v-if="erreurHistorique" class="inline-error" role="alert">Historique indisponible : {{ erreurHistorique }}</p>
        <div v-else class="history-summary"><span>Reste à payer sur les ventes renvoyées</span><strong>{{ formaterMontant(totalResteVisible) }} FCFA</strong></div>
        <DataTable :columns="[{ key: 'numero', label: 'Vente' }, { key: 'date_vente', label: 'Date' }, { key: 'montant_total', label: 'Total' }, { key: 'reste_a_payer', label: 'Reste' }]" :rows="historiqueVentes" caption="Ventes associées à ce client et accessibles à votre rôle" empty-title="Aucune vente visible" empty-message="Aucune vente associée n’est renvoyée par l’API pour ce client.">
          <template #cell-date_vente="{ value }">{{ new Date(value).toLocaleDateString('fr-FR') }}</template>
          <template #cell-montant_total="{ value }">{{ formaterMontant(value) }} FCFA</template>
          <template #cell-reste_a_payer="{ value }"><strong>{{ formaterMontant(value) }} FCFA</strong></template>
        </DataTable>
      </template>
      <template #footer><BaseButton variant="secondary" @click="detailsOuverts = false">Fermer</BaseButton></template>
    </BaseModal>
    <Toast :show="notification.show" :message="notification.message" :variant="notification.variant" @dismiss="notification.show = false" />
  </section>
</template>

<style scoped>
.directory-page { display: grid; gap: 1rem; }
.directory-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr)); }
.filtre-contact { display: grid; gap: 0.25rem; color: var(--gf-color-muted); font-size: var(--gf-text-xs); font-weight: 650; }
.row-actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 0.35rem; }
.directory-form { display: grid; gap: 0.9rem; }
.inline-error { margin: 0; color: var(--gf-color-danger); font-size: var(--gf-text-sm); }
.scope-note { margin: -0.35rem 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-xs); }
.detail-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.9rem; margin: 0 0 1.3rem; }
.detail-grid div { min-width: 0; padding: 0.75rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); }
.detail-grid dt { color: var(--gf-color-muted); font-size: var(--gf-text-xs); }
.detail-grid dd { margin: 0.2rem 0 0; overflow-wrap: anywhere; font-size: var(--gf-text-sm); font-weight: 600; }
.detail-wide { grid-column: 1 / -1; }
.history-heading { display: flex; align-items: center; justify-content: space-between; gap: 0.8rem; margin: 0 0 0.65rem; }
.history-heading h3 { margin: 0; font-size: var(--gf-text-md); }
.history-summary { display: flex; justify-content: space-between; gap: 1rem; margin-bottom: 0.8rem; padding: 0.8rem; border-radius: var(--gf-radius-sm); background: #fff8e9; color: #80550e; font-size: var(--gf-text-sm); }
.history-summary strong { white-space: nowrap; }
@media (max-width: 34rem) { .detail-grid { grid-template-columns: 1fr; } .detail-wide { grid-column: auto; } .row-actions { justify-content: flex-start; } .history-heading, .history-summary { align-items: flex-start; flex-direction: column; } }
</style>
