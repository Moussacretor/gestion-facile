<template>
  <main class="treasury-page">
    <PageHeader title="Trésorerie" eyebrow="Comptes et opérations" description="Consultez les soldes et suivez les mouvements financiers de l’entreprise.">
      <template #actions><BaseButton variant="secondary" icon="plus" @click="ouvrirFormulaire('operation')">Nouvelle opération</BaseButton><BaseButton icon="arrowRight" @click="ouvrirFormulaire('transfert')">Transférer</BaseButton></template>
    </PageHeader>

    <StatePanel v-if="chargementResume" state="loading" message="Chargement des comptes et des soldes…" />
    <StatePanel v-else-if="erreurResume" state="error" title="Résumé indisponible" :message="erreurResume" @retry="chargerResume" />
    <section v-else-if="resume" class="treasury-section" aria-label="Résumé de trésorerie">
      <div class="section-heading"><div><p class="section-eyebrow">Situation actuelle</p><h2>Soldes et flux</h2></div></div>
      <div class="treasury-stats">
        <StatCard title="Solde total" :value="fcfa(resume.solde_total)" description="Comptes actifs et inactifs" icon="wallet" tone="positive" />
        <StatCard v-for="type in typesCompte" :key="type.code" :title="type.label" :value="fcfa(soldeParType(type.code))" :description="compteParType(type.code)?.nom || 'Compte non configuré'" icon="wallet" />
        <StatCard title="Total des entrées" :value="fcfa(resume.total_entrees)" description="Journal complet" icon="check" tone="positive" />
        <StatCard title="Total des sorties" :value="fcfa(resume.total_sorties)" description="Journal complet" icon="arrowRight" tone="warning" />
      </div>
    </section>

    <section class="treasury-section">
      <div class="section-heading"><div><p class="section-eyebrow">Comptes financiers</p><h2>Comptes</h2><p class="section-description">Les soldes proviennent des écritures du journal.</p></div><BaseButton variant="secondary" icon="plus" :disabled="typesDisponibles.length === 0" @click="ouvrirFormulaire('compte')">Ajouter un compte</BaseButton></div>
      <StatePanel v-if="erreurComptes" state="error" title="Comptes indisponibles" :message="erreurComptes" @retry="chargerResume" />
      <StatePanel v-else-if="!chargementResume && resume?.comptes.length === 0" state="empty" title="Aucun compte configuré" message="Ajoutez une caisse, un compte bancaire ou un portefeuille Mobile Money." />
      <div v-else class="account-grid">
        <article v-for="compte in resume?.comptes || []" :key="compte.id" class="account-card">
          <div class="account-heading"><div><BaseBadge variant="info">{{ libelleType(compte.type_compte) }}</BaseBadge><h3>{{ compte.nom }}</h3></div><BaseBadge :variant="compte.actif ? 'success' : 'neutral'" dot>{{ compte.actif ? 'Actif' : 'Inactif' }}</BaseBadge></div>
          <p class="account-balance">{{ fcfa(compte.solde) }}</p><p class="account-date">Créé le {{ formaterDate(compte.date_creation) }}</p>
          <BaseButton size="sm" variant="secondary" icon="edit" @click="editerCompte(compte)">Modifier le compte</BaseButton>
        </article>
      </div>
    </section>

    <section class="treasury-section">
      <div class="section-heading"><div><p class="section-eyebrow">Historique</p><h2>Journal des opérations</h2><p class="section-description">Entrées, sorties, paiements commerciaux et transferts.</p></div><BaseButton variant="secondary" icon="refresh" :loading="chargementOperations" loading-label="Actualisation…" @click="chargerOperations">Actualiser</BaseButton></div>
      <form class="filter-panel" @submit.prevent="chargerOperations">
        <FormField label="Depuis"><template #default="{ id }"><input :id="id" v-model="filtres.date_debut" type="date"></template></FormField>
        <FormField label="Jusqu’au"><template #default="{ id }"><input :id="id" v-model="filtres.date_fin" type="date"></template></FormField>
        <FormField label="Compte"><template #default="{ id }"><select :id="id" v-model="filtres.compte"><option value="">Tous les comptes</option><option v-for="compte in resume?.comptes || []" :key="compte.id" :value="compte.id">{{ compte.nom }}</option></select></template></FormField>
        <FormField label="Type"><template #default="{ id }"><select :id="id" v-model="filtres.type"><option value="">Toutes les opérations</option><option value="ENTREE">Entrée</option><option value="SORTIE">Sortie</option></select></template></FormField>
        <div class="filter-actions"><BaseButton type="submit">Filtrer</BaseButton><BaseButton type="button" variant="ghost" @click="reinitialiserFiltres">Effacer</BaseButton></div>
      </form>
      <StatePanel v-if="erreurOperations" state="error" title="Journal indisponible" :message="erreurOperations" @retry="chargerOperations" />
      <DataTable v-else :columns="colonnesOperations" :rows="operations" row-key="id" caption="Journal des opérations financières" :loading="chargementOperations" empty-title="Aucune opération trouvée" empty-message="Modifiez les filtres ou enregistrez une nouvelle opération.">
        <template #cell-date_mouvement="{ row }">{{ formaterDate(row.date_mouvement) }}</template>
        <template #cell-type_mouvement_libelle="{ row }"><BaseBadge :variant="row.type_mouvement === 'ENTREE' ? 'success' : 'warning'" dot>{{ row.type_mouvement_libelle }}<span class="origin-label">{{ row.origine_libelle }}</span></BaseBadge></template>
        <template #cell-motif="{ row }"><span class="operation-motif">{{ row.motif }}<small v-if="row.reference">Réf. {{ row.reference }}</small></span></template>
        <template #cell-montant="{ row }"><strong :class="row.type_mouvement === 'ENTREE' ? 'positive-value' : 'warning-value'">{{ row.type_mouvement === 'ENTREE' ? '+' : '−' }} {{ fcfa(row.montant) }}</strong></template>
        <template #cell-actions="{ row }"><div class="operation-actions"><BaseButton size="sm" variant="secondary" @click="operationSelectionnee = row">Détail</BaseButton><BaseButton v-if="row.origine === 'MANUELLE' || row.origine === 'TRANSFERT'" size="sm" variant="danger" @click="annulerOperation(row)">Annuler</BaseButton></div></template>
      </DataTable>
      <div v-if="!chargementOperations && !erreurOperations && pagination.count > 0" class="pagination-journal"><span>{{ pagination.count }} opération(s) · page {{ pagination.page }}</span><div><BaseButton variant="secondary" :disabled="!pagination.previous" @click="chargerOperations(pagination.page - 1)">Précédent</BaseButton><BaseButton variant="secondary" :disabled="!pagination.next" @click="chargerOperations(pagination.page + 1)">Suivant</BaseButton></div></div>
    </section>

    <BaseModal :open="Boolean(typeFormulaire)" :title="titreFormulaire" :description="descriptionFormulaire" size="md" @update:open="!$event && fermerFormulaire()">
      <template v-if="typeFormulaire === 'compte'"><form class="treasury-form" @submit.prevent="enregistrerCompte"><p class="form-hint">Le solde initial est nul. Enregistrez une entrée pour refléter les fonds déjà disponibles.</p><FormField label="Nom du compte" required><template #default="{ id }"><input :id="id" v-model.trim="formCompte.nom" required maxlength="100" placeholder="Ex. Caisse principale"></template></FormField><FormField label="Type de compte" required><template #default="{ id }"><select :id="id" v-model="formCompte.type_compte" required :disabled="Boolean(compteEnEdition)"><option v-for="type in typesDisponibles" :key="type.code" :value="type.code">{{ type.label }}</option><option v-if="compteEnEdition" :value="formCompte.type_compte">{{ libelleType(formCompte.type_compte) }}</option></select></template></FormField><label class="checkbox-field"><input v-model="formCompte.actif" type="checkbox">Compte actif</label><p v-if="erreurFormulaire" class="inline-error" role="alert">{{ erreurFormulaire }}</p></form></template>
      <template v-else-if="typeFormulaire === 'operation'"><form class="treasury-form" @submit.prevent="enregistrerOperation"><p class="form-hint">Une sortie supérieure au solde disponible sera refusée.</p><StatePanel v-if="comptesActifs.length === 0" state="error" title="Aucun compte actif" message="Activez ou créez un compte avant d’enregistrer une opération." /><FormField label="Type d’opération" required><template #default="{ id }"><select :id="id" v-model="formOperation.type_mouvement"><option value="ENTREE">Entrée d’argent</option><option value="SORTIE">Sortie d’argent</option></select></template></FormField><FormField label="Compte" required><template #default="{ id }"><select :id="id" v-model="formOperation.compte" required><option disabled value="">Choisir un compte actif</option><option v-for="compte in comptesActifs" :key="compte.id" :value="compte.id">{{ compte.nom }}</option></select></template></FormField><FormField label="Montant (FCFA)" required><template #default="{ id }"><input :id="id" v-model="formOperation.montant" type="number" min="1" step="1" required></template></FormField><FormField label="Motif" required><template #default="{ id }"><input :id="id" v-model.trim="formOperation.motif" maxlength="255" required></template></FormField><FormField label="Référence" help="Facultative"><template #default="{ id }"><input :id="id" v-model.trim="formOperation.reference" maxlength="100"></template></FormField><p v-if="erreurFormulaire" class="inline-error" role="alert">{{ erreurFormulaire }}</p></form></template>
      <template v-else><form class="treasury-form" @submit.prevent="enregistrerTransfert"><p class="form-hint">Le transfert crée simultanément une sortie et une entrée de même montant.</p><StatePanel v-if="comptesActifs.length < 2" state="error" title="Deux comptes actifs nécessaires" message="Un transfert nécessite un compte source et un compte destination actifs." /><FormField label="Compte source" required><template #default="{ id }"><select :id="id" v-model="formTransfert.compte_source" required><option disabled value="">Choisir le compte source</option><option v-for="compte in comptesActifs" :key="compte.id" :value="compte.id">{{ compte.nom }} — {{ fcfa(compte.solde) }}</option></select></template></FormField><FormField label="Compte destination" required><template #default="{ id }"><select :id="id" v-model="formTransfert.compte_destination" required><option disabled value="">Choisir le compte destination</option><option v-for="compte in comptesActifs" :key="compte.id" :value="compte.id">{{ compte.nom }}</option></select></template></FormField><FormField label="Montant (FCFA)" required><template #default="{ id }"><input :id="id" v-model="formTransfert.montant" type="number" min="1" step="1" required></template></FormField><FormField label="Motif" required><template #default="{ id }"><input :id="id" v-model.trim="formTransfert.motif" maxlength="255" required></template></FormField><FormField label="Référence" help="Facultative"><template #default="{ id }"><input :id="id" v-model.trim="formTransfert.reference" maxlength="100"></template></FormField><p v-if="erreurFormulaire" class="inline-error" role="alert">{{ erreurFormulaire }}</p></form></template>
      <template #footer><BaseButton variant="secondary" @click="fermerFormulaire">Annuler</BaseButton><BaseButton v-if="typeFormulaire === 'compte'" :loading="enregistrement" loading-label="Enregistrement…" @click="enregistrerCompte">Enregistrer</BaseButton><BaseButton v-else-if="typeFormulaire === 'operation'" :loading="enregistrement" loading-label="Enregistrement…" :disabled="comptesActifs.length === 0" @click="enregistrerOperation">Enregistrer</BaseButton><BaseButton v-else :loading="enregistrement" loading-label="Transfert…" :disabled="comptesActifs.length < 2" @click="enregistrerTransfert">Effectuer le transfert</BaseButton></template>
    </BaseModal>

    <BaseModal :open="Boolean(operationSelectionnee)" title="Détail de l’opération" description="Informations du journal financier" size="md" @update:open="!$event && (operationSelectionnee = null)"><dl v-if="operationSelectionnee" class="operation-details"><dt>Montant</dt><dd>{{ fcfa(operationSelectionnee.montant) }}</dd><dt>Type</dt><dd>{{ operationSelectionnee.type_mouvement_libelle }}</dd><dt>Compte</dt><dd>{{ operationSelectionnee.compte_nom }}</dd><dt>Origine</dt><dd>{{ operationSelectionnee.origine_libelle }}</dd><dt>Date</dt><dd>{{ formaterDate(operationSelectionnee.date_mouvement) }}</dd><dt>Motif</dt><dd>{{ operationSelectionnee.motif }}</dd><dt>Référence</dt><dd>{{ operationSelectionnee.reference || '—' }}</dd><dt v-if="operationSelectionnee.transfert_id">Identifiant transfert</dt><dd v-if="operationSelectionnee.transfert_id">{{ operationSelectionnee.transfert_id }}</dd></dl><template #footer><BaseButton variant="secondary" @click="operationSelectionnee = null">Fermer</BaseButton></template></BaseModal>
    <ConfirmDialog v-model:open="confirmationAnnulation" title="Annuler cette opération ?" :message="operationAAnnuler ? `L’opération ${operationAAnnuler.reference || `n° ${operationAAnnuler.id}`} sera annulée et restera visible dans l’historique.` : 'Confirmer l’annulation de cette opération.'" confirm-label="Confirmer l’annulation" destructive :loading="annulationEnCours" loading-label="Annulation…" @confirm="confirmerAnnulation" />
    <Toast :show="notification.show" :message="notification.message" :variant="notification.variant" @dismiss="notification.show = false" />
  </main>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import api from '../services/api'
import PageHeader from '../components/ui/PageHeader.vue'
import BaseButton from '../components/ui/BaseButton.vue'
import BaseBadge from '../components/ui/BaseBadge.vue'
import StatCard from '../components/ui/StatCard.vue'
import StatePanel from '../components/ui/StatePanel.vue'
import DataTable from '../components/ui/DataTable.vue'
import FormField from '../components/ui/FormField.vue'
import BaseModal from '../components/ui/BaseModal.vue'
import ConfirmDialog from '../components/ui/ConfirmDialog.vue'
import Toast from '../components/ui/Toast.vue'

defineOptions({ name: 'VueDuModuleTresorerie' })

const typesCompte = [
  { code: 'CAISSE', label: 'Caisse' },
  { code: 'BANQUE', label: 'Banque' },
  { code: 'MOBILE_MONEY', label: 'Mobile Money' },
]

const resume = ref(null)
const operations = ref([])
const chargementResume = ref(true)
const chargementOperations = ref(true)
const erreurResume = ref('')
const erreurComptes = ref('')
const erreurOperations = ref('')
const erreurFormulaire = ref('')
const enregistrement = ref(false)
const typeFormulaire = ref('')
const compteEnEdition = ref(null)
const operationSelectionnee = ref(null)
const filtres = reactive({ date_debut: '', date_fin: '', compte: '', type: '' })
const pagination = reactive({ count: 0, next: false, previous: false, page: 1 })
const formCompte = reactive({ nom: '', type_compte: '', actif: true })
const formOperation = reactive({ type_mouvement: 'ENTREE', compte: '', montant: '', motif: '', reference: '' })
const formTransfert = reactive({ compte_source: '', compte_destination: '', montant: '', motif: '', reference: '' })
// L’annulation reste explicite et ne part vers l’API qu’après confirmation.
const operationAAnnuler = ref(null)
const confirmationAnnulation = ref(false)
const annulationEnCours = ref(false)
const notification = ref({ show: false, message: '', variant: 'info' })
const notifier = (message, variant = 'info') => {
  notification.value = { show: true, message, variant }
}

const colonnesOperations = [
  { key: 'date_mouvement', label: 'Date' },
  { key: 'compte_nom', label: 'Compte' },
  { key: 'type_mouvement_libelle', label: 'Opération' },
  { key: 'motif', label: 'Motif et référence' },
  { key: 'montant', label: 'Montant', align: 'right' },
  { key: 'actions', label: 'Actions', align: 'right' },
]

const titreFormulaire = computed(() => typeFormulaire.value === 'compte'
  ? (compteEnEdition.value ? 'Modifier le compte' : 'Ajouter un compte')
  : typeFormulaire.value === 'operation' ? 'Nouvelle opération' : 'Transfert entre comptes')
const descriptionFormulaire = computed(() => typeFormulaire.value === 'compte'
  ? 'Les soldes restent issus des opérations du journal.'
  : typeFormulaire.value === 'operation'
    ? 'Enregistrer une entrée ou une sortie sur un compte actif.'
    : 'Le transfert enregistre les deux mouvements liés sur des comptes de l’entreprise.')

const comptesActifs = computed(() => (resume.value?.comptes || []).filter(compte => compte.actif))
const typesDisponibles = computed(() => resume.value
  ? typesCompte.filter(type => !resume.value.comptes.some(compte => compte.type_compte === type.code))
  : [])

function compteParType(type) {
  return resume.value?.comptes.find(compte => compte.type_compte === type)
}

function soldeParType(type) {
  return compteParType(type)?.solde || 0
}

function libelleType(type) {
  return typesCompte.find(item => item.code === type)?.label || type
}

function extraireListe(data) {
  if (Array.isArray(data)) return data
  if (Array.isArray(data?.results)) return data.results
  throw new Error('Format de réponse reçu inattendu.')
}

// Charge le résumé agrégé et les comptes depuis la base, sans recomposer des soldes fictifs dans le navigateur.
async function chargerResume() {
  chargementResume.value = true
  erreurResume.value = ''
  erreurComptes.value = ''
  try {
    const { data } = await api.get('comptes-tresorerie/resume/')
    resume.value = data
  } catch (erreur) {
    console.error('Erreur de chargement du résumé de trésorerie :', erreur)
    erreurResume.value = 'Impossible de charger les comptes et leurs soldes.'
    erreurComptes.value = erreurResume.value
    resume.value = null
  } finally {
    chargementResume.value = false
  }
}

// Les filtres sont transmis au backend pour réduire le journal renvoyé à l’écran.
async function chargerOperations(page = 1) {
  chargementOperations.value = true
  erreurOperations.value = ''
  const params = { ...Object.fromEntries(Object.entries(filtres).filter(([, valeur]) => valeur !== '')), page }
  try {
    const { data } = await api.get('mouvements-tresorerie/', { params })
    operations.value = extraireListe(data)
    pagination.count = data.count ?? operations.value.length
    pagination.next = Boolean(data.next)
    pagination.previous = Boolean(data.previous)
    pagination.page = page
  } catch (erreur) {
    console.error('Erreur de chargement du journal de trésorerie :', erreur)
    erreurOperations.value = 'Impossible de charger les opérations. Vérifiez les filtres et réessayez.'
    operations.value = []
  } finally {
    chargementOperations.value = false
  }
}

function ouvrirFormulaire(type) {
  typeFormulaire.value = type
  erreurFormulaire.value = ''
  if (type === 'compte') {
    compteEnEdition.value = null
    formCompte.nom = ''
    formCompte.type_compte = typesDisponibles.value[0]?.code || ''
    formCompte.actif = true
  }
}

function editerCompte(compte) {
  compteEnEdition.value = compte
  formCompte.nom = compte.nom
  formCompte.type_compte = compte.type_compte
  formCompte.actif = compte.actif
  erreurFormulaire.value = ''
  typeFormulaire.value = 'compte'
}

function fermerFormulaire() {
  typeFormulaire.value = ''
  compteEnEdition.value = null
  erreurFormulaire.value = ''
}

function messageErreurApi(erreur, fallback) {
  const donnees = erreur.response?.data
  if (typeof donnees?.detail === 'string') return donnees.detail
  if (donnees && typeof donnees === 'object') {
    const premier = Object.values(donnees).flat(Infinity).find(valeur => typeof valeur === 'string')
    if (premier) return premier
  }
  return fallback
}

async function enregistrerCompte() {
  const compteModifie = Boolean(compteEnEdition.value)
  enregistrement.value = true
  erreurFormulaire.value = ''
  const donnees = { nom: formCompte.nom, type_compte: formCompte.type_compte, actif: formCompte.actif }
  try {
    if (compteEnEdition.value) await api.patch(`comptes-tresorerie/${compteEnEdition.value.id}/`, donnees)
    else await api.post('comptes-tresorerie/', donnees)
    Object.assign(formCompte, { nom: '', type_compte: '', actif: true })
    fermerFormulaire()
    await chargerResume()
    notifier(compteModifie ? 'Compte modifié.' : 'Compte enregistré.', 'success')
  } catch (erreur) {
    erreurFormulaire.value = messageErreurApi(erreur, 'Impossible d’enregistrer ce compte.')
  } finally {
    enregistrement.value = false
  }
}

async function enregistrerOperation() {
  enregistrement.value = true
  erreurFormulaire.value = ''
  try {
    await api.post('mouvements-tresorerie/', {
      compte: Number(formOperation.compte),
      type_mouvement: formOperation.type_mouvement,
      montant: formOperation.montant,
      motif: formOperation.motif,
      reference: formOperation.reference,
    })
    Object.assign(formOperation, { type_mouvement: 'ENTREE', compte: '', montant: '', motif: '', reference: '' })
    fermerFormulaire()
    await Promise.all([chargerResume(), chargerOperations(1)])
    notifier('Opération enregistrée.', 'success')
  } catch (erreur) {
    erreurFormulaire.value = messageErreurApi(erreur, 'Impossible d’enregistrer cette opération.')
  } finally {
    enregistrement.value = false
  }
}

async function enregistrerTransfert() {
  enregistrement.value = true
  erreurFormulaire.value = ''
  try {
    await api.post('transferts-tresorerie/', {
      compte_source: Number(formTransfert.compte_source),
      compte_destination: Number(formTransfert.compte_destination),
      montant: formTransfert.montant,
      motif: formTransfert.motif,
      reference: formTransfert.reference,
    })
    Object.assign(formTransfert, { compte_source: '', compte_destination: '', montant: '', motif: '', reference: '' })
    fermerFormulaire()
    await Promise.all([chargerResume(), chargerOperations(1)])
    notifier('Transfert effectué.', 'success')
  } catch (erreur) {
    erreurFormulaire.value = messageErreurApi(erreur, 'Impossible d’effectuer ce transfert.')
  } finally {
    enregistrement.value = false
  }
}

function annulerOperation(operation) {
  operationAAnnuler.value = operation
  confirmationAnnulation.value = true
}

async function confirmerAnnulation() {
  const operation = operationAAnnuler.value
  if (!operation) return
  annulationEnCours.value = true
  try {
    await api.post(`mouvements-tresorerie/${operation.id}/annuler/`)
    confirmationAnnulation.value = false
    operationAAnnuler.value = null
    await Promise.all([chargerResume(), chargerOperations()])
    notifier('Annulation enregistrée dans le journal.', 'success')
  } catch (erreur) {
    erreurOperations.value = messageErreurApi(erreur, 'Impossible d’annuler cette opération.')
    notifier(erreurOperations.value, 'error')
  } finally {
    annulationEnCours.value = false
  }
}

function reinitialiserFiltres() {
  Object.assign(filtres, { date_debut: '', date_fin: '', compte: '', type: '' })
  chargerOperations()
}

function fcfa(montant) {
  return new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'XOF', maximumFractionDigits: 0 }).format(Number(montant || 0))
}

function formaterDate(date) {
  return new Date(date).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short', timeZone: 'Africa/Bamako' })
}

onMounted(() => {
  chargerResume()
  chargerOperations()
})
</script>

<style scoped>
.treasury-page { display: grid; min-width: 0; gap: var(--gf-space-6); padding-bottom: var(--gf-space-8); }
.treasury-section { display: grid; min-width: 0; gap: var(--gf-space-4); }
.section-heading { display: flex; min-width: 0; align-items: flex-end; justify-content: space-between; gap: var(--gf-space-4); }
.section-heading h2 { margin: 0; color: var(--gf-color-ink); font-size: clamp(1.15rem, 1.7vw, 1.4rem); letter-spacing: -.02em; }
.section-eyebrow { margin: 0 0 var(--gf-space-1); color: var(--gf-color-brand-700); font-size: var(--gf-text-xs); font-weight: 750; letter-spacing: .09em; text-transform: uppercase; }
.section-description { margin: var(--gf-space-2) 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.treasury-stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--gf-space-3); }
.account-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--gf-space-4); }
.account-card { display: grid; min-width: 0; gap: var(--gf-space-3); padding: var(--gf-space-5); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.account-heading { display: flex; min-width: 0; align-items: flex-start; justify-content: space-between; gap: var(--gf-space-3); }
.account-heading h3 { margin: .5rem 0 0; color: var(--gf-color-ink); font-size: var(--gf-text-md); overflow-wrap: anywhere; }
.account-balance { margin: 0; color: var(--gf-color-ink); font-size: clamp(1.4rem, 2.2vw, 1.9rem); font-weight: 750; letter-spacing: -.03em; overflow-wrap: anywhere; }
.account-date { margin: 0; color: var(--gf-color-muted); font-size: var(--gf-text-xs); }
.filter-panel { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)) auto; align-items: end; gap: var(--gf-space-3); padding: var(--gf-space-4); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: #f8faf8; }
.filter-actions { display: flex; flex-wrap: wrap; gap: var(--gf-space-2); }
.operation-actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: .4rem; }
.origin-label { display: block; margin-top: .15rem; font-size: .68rem; font-weight: 500; }
.operation-motif { display: grid; gap: .2rem; overflow-wrap: anywhere; }
.operation-motif small { color: var(--gf-color-muted); font-size: var(--gf-text-xs); }
.pagination-journal { display: flex; align-items: center; justify-content: space-between; gap: var(--gf-space-3); color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.pagination-journal > div { display: flex; flex-wrap: wrap; gap: var(--gf-space-2); }
.treasury-form { display: grid; min-width: 0; gap: var(--gf-space-4); }
.form-hint { margin: 0; padding: .8rem .9rem; border-radius: var(--gf-radius-sm); background: var(--gf-color-brand-100); color: var(--gf-color-brand-800); font-size: var(--gf-text-sm); line-height: 1.5; }
.checkbox-field { display: flex; min-height: 2.75rem; align-items: center; gap: .65rem; color: var(--gf-color-ink); font-size: var(--gf-text-sm); font-weight: 600; }
.checkbox-field input { width: 1.15rem; height: 1.15rem; accent-color: var(--gf-color-brand-700); }
.inline-error { margin: 0; padding: .75rem .9rem; border-radius: var(--gf-radius-sm); background: #fcebea; color: var(--gf-color-danger); font-size: var(--gf-text-sm); }
.operation-details { display: grid; grid-template-columns: minmax(6rem, .7fr) minmax(0, 1.3fr); gap: 0 var(--gf-space-4); margin: 0; }
.operation-details dt, .operation-details dd { padding: .8rem 0; border-bottom: 1px solid var(--gf-color-border); }
.operation-details dt { color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.operation-details dd { margin: 0; color: var(--gf-color-ink); font-size: var(--gf-text-sm); font-weight: 650; overflow-wrap: anywhere; }
.positive-value { color: var(--gf-color-success) !important; }
.warning-value { color: var(--gf-color-warning) !important; }
@media (max-width: 64rem) { .treasury-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } .account-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .filter-panel { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 48rem) { .treasury-page { gap: var(--gf-space-5); } .treasury-section { gap: var(--gf-space-3); } .section-heading { align-items: flex-start; flex-direction: column; } .section-heading > *:last-child { width: 100%; } .account-grid, .treasury-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } .filter-panel { grid-template-columns: 1fr 1fr; padding: var(--gf-space-3); } .filter-actions { grid-column: 1 / -1; } .filter-actions > * { flex: 1 1 auto; } .operation-actions { flex-direction: column; } .pagination-journal { align-items: flex-start; flex-direction: column; } .pagination-journal > div, .pagination-journal > div > * { width: 100%; } }
@media (max-width: 24rem) { .account-grid, .treasury-stats, .filter-panel { grid-template-columns: 1fr; } .filter-actions { grid-column: auto; } }
</style>
