<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import api, { messageErreurApi } from '../services/api'
import {
  creerFournisseur,
  listerFournisseurs,
  modifierFournisseur,
  obtenirFournisseur,
} from '../services/partenaires'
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

defineOptions({ name: 'GestionFournisseurs' })

const fournisseurs = ref([])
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
const fournisseurEdite = ref(null)
const fournisseurDetail = ref(null)
const historiqueAchats = ref([])
const compteurRequete = ref(0)
let minuteurRecherche

const formulaire = reactive({ nom: '', telephone: '', email: '', adresse: '' })
const colonnes = [
  { key: 'nom', label: 'Fournisseur' },
  { key: 'telephone', label: 'Téléphone' },
  { key: 'email', label: 'Email' },
  { key: 'adresse', label: 'Adresse' },
  { key: 'actions', label: 'Actions', align: 'right' },
]

const fournisseursFiltres = computed(() => fournisseurs.value.filter(fournisseur => {
  const avecContact = Boolean(fournisseur.telephone || fournisseur.email)
  return filtreContact.value === 'tous'
    || (filtreContact.value === 'contact' && avecContact)
    || (filtreContact.value === 'sans-contact' && !avecContact)
}))
const totalDetteVisible = computed(() => historiqueAchats.value.reduce((total, achat) => total + Number(achat.reste_a_payer || 0), 0))
const formaterMontant = valeur => Number(valeur || 0).toLocaleString('fr-FR', { maximumFractionDigits: 0 })

async function chargerFournisseurs(terme = recherche.value) {
  const requeteCourante = ++compteurRequete.value
  chargement.value = true
  erreur.value = ''
  try {
    const resultat = await listerFournisseurs(terme.trim())
    if (requeteCourante === compteurRequete.value) fournisseurs.value = Array.isArray(resultat) ? resultat : []
  } catch (cause) {
    if (requeteCourante === compteurRequete.value) erreur.value = messageErreurApi(cause)
  } finally {
    if (requeteCourante === compteurRequete.value) chargement.value = false
  }
}

function ouvrirCreation() {
  fournisseurEdite.value = null
  Object.assign(formulaire, { nom: '', telephone: '', email: '', adresse: '' })
  erreur.value = ''
  formulaireOuvert.value = true
}

function ouvrirModification(fournisseur) {
  fournisseurEdite.value = fournisseur
  Object.assign(formulaire, {
    nom: fournisseur.nom || '',
    telephone: fournisseur.telephone || '',
    email: fournisseur.email || '',
    adresse: fournisseur.adresse || '',
  })
  erreur.value = ''
  formulaireOuvert.value = true
}

async function enregistrerFournisseur() {
  erreur.value = ''
  enregistrement.value = true
  const donnees = {
    nom: formulaire.nom.trim(),
    telephone: formulaire.telephone.trim(),
    email: formulaire.email.trim(),
    adresse: formulaire.adresse.trim(),
  }
  try {
    if (fournisseurEdite.value) await modifierFournisseur(fournisseurEdite.value.id, donnees)
    else await creerFournisseur(donnees)
    formulaireOuvert.value = false
    notification.message = fournisseurEdite.value ? 'Les informations du fournisseur ont été mises à jour.' : 'Le fournisseur a été ajouté.'
    notification.variant = 'success'
    notification.show = true
    await chargerFournisseurs()
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  } finally {
    enregistrement.value = false
  }
}

async function ouvrirDetails(fournisseur) {
  detailsOuverts.value = true
  detailChargement.value = true
  erreurHistorique.value = ''
  historiqueAchats.value = []
  try {
    fournisseurDetail.value = await obtenirFournisseur(fournisseur.id)
    try {
      const reponse = await api.get('achats/')
      const achats = reponse.data?.results ?? reponse.data
      historiqueAchats.value = Array.isArray(achats)
        ? achats.filter(achat => Number(achat.fournisseur) === Number(fournisseur.id))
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
  minuteurRecherche = setTimeout(() => chargerFournisseurs(), 250)
})
onMounted(chargerFournisseurs)
onBeforeUnmount(() => {
  if (minuteurRecherche) clearTimeout(minuteurRecherche)
})
</script>

<template>
  <section class="directory-page">
    <PageHeader title="Fournisseurs" eyebrow="Approvisionnements" description="Gérez les contacts de votre entreprise et consultez les achats et dettes renvoyés par l’API.">
      <template #actions><BaseButton icon="plus" @click="ouvrirCreation">Ajouter un fournisseur</BaseButton></template>
    </PageHeader>

    <div class="directory-stats"><StatCard title="Fournisseurs affichés" :value="fournisseursFiltres.length" icon="building" :loading="chargement" description="Résultat de la recherche courante" /></div>
    <StatePanel v-if="erreur && !fournisseurs.length && !chargement" state="error" title="Fournisseurs indisponibles" :message="erreur" @retry="chargerFournisseurs" />
    <template v-else>
      <SearchFilterBar v-model="recherche" placeholder="Nom, téléphone ou email…" label="Rechercher un fournisseur" :loading="chargement">
        <template #filters="{ disabled }">
          <label class="filtre-contact">Coordonnées
            <select v-model="filtreContact" :disabled="disabled" aria-label="Filtrer les fournisseurs selon leurs coordonnées">
              <option value="tous">Tous</option><option value="contact">Avec téléphone ou email</option><option value="sans-contact">Sans coordonnées</option>
            </select>
          </label>
        </template>
      </SearchFilterBar>

      <DataTable :columns="colonnes" :rows="fournisseursFiltres" :loading="chargement" caption="Fournisseurs de l’entreprise active" empty-title="Aucun fournisseur trouvé" empty-message="Ajoutez un fournisseur ou modifiez votre recherche.">
        <template #cell-nom="{ row }"><strong>{{ row.nom }}</strong></template>
        <template #cell-actions="{ row }"><div class="row-actions"><BaseButton size="sm" variant="secondary" @click="ouvrirDetails(row)">Détails</BaseButton><BaseButton size="sm" variant="ghost" icon="edit" @click="ouvrirModification(row)">Modifier</BaseButton></div></template>
      </DataTable>
    </template>

    <BaseModal v-model:open="formulaireOuvert" :title="fournisseurEdite ? 'Modifier le fournisseur' : 'Ajouter un fournisseur'" description="Ces informations alimentent la sélection fournisseur des achats." size="md">
      <form id="form-fournisseur" class="directory-form" @submit.prevent="enregistrerFournisseur">
        <FormField label="Nom ou raison sociale" required><template #default="champ"><input v-bind="champ" v-model="formulaire.nom" autocomplete="organization" required></template></FormField>
        <FormField label="Téléphone"><template #default="champ"><input v-bind="champ" v-model="formulaire.telephone" type="tel" autocomplete="tel"></template></FormField>
        <FormField label="Email"><template #default="champ"><input v-bind="champ" v-model="formulaire.email" type="email" autocomplete="email"></template></FormField>
        <FormField label="Adresse"><template #default="champ"><textarea v-bind="champ" v-model="formulaire.adresse" rows="3" autocomplete="street-address"></textarea></template></FormField>
        <p v-if="erreur" class="inline-error" role="alert">{{ erreur }}</p>
      </form>
      <template #footer><BaseButton variant="secondary" :disabled="enregistrement" @click="formulaireOuvert = false">Annuler</BaseButton><BaseButton type="submit" form="form-fournisseur" :loading="enregistrement" loading-label="Enregistrement…">{{ fournisseurEdite ? 'Enregistrer' : 'Créer le fournisseur' }}</BaseButton></template>
    </BaseModal>

    <BaseModal v-model:open="detailsOuverts" title="Détail du fournisseur" :description="fournisseurDetail?.nom || ''" size="lg">
      <StatePanel v-if="detailChargement" state="loading" message="Chargement du fournisseur et de ses achats…" />
      <template v-else-if="fournisseurDetail">
        <dl class="detail-grid"><div><dt>Téléphone</dt><dd>{{ fournisseurDetail.telephone || 'Non renseigné' }}</dd></div><div><dt>Email</dt><dd>{{ fournisseurDetail.email || 'Non renseigné' }}</dd></div><div class="detail-wide"><dt>Adresse</dt><dd>{{ fournisseurDetail.adresse || 'Non renseignée' }}</dd></div></dl>
        <div class="history-heading"><h3>Historique des achats</h3><BaseBadge variant="info">{{ historiqueAchats.length }} achat(s)</BaseBadge></div>
        <p v-if="erreurHistorique" class="inline-error" role="alert">Historique indisponible : {{ erreurHistorique }}</p>
        <div v-else class="history-summary"><span>Reste à payer sur les achats renvoyés</span><strong>{{ formaterMontant(totalDetteVisible) }} FCFA</strong></div>
        <DataTable :columns="[{ key: 'numero', label: 'Achat' }, { key: 'date_achat', label: 'Date' }, { key: 'montant_total', label: 'Total' }, { key: 'reste_a_payer', label: 'Reste' }]" :rows="historiqueAchats" caption="Achats associés à ce fournisseur dans l’entreprise active" empty-title="Aucun achat trouvé" empty-message="Aucun achat associé n’est renvoyé par l’API pour ce fournisseur.">
          <template #cell-date_achat="{ value }">{{ new Date(value).toLocaleDateString('fr-FR') }}</template>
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
