<template>
  <main class="page-inventaires">
    <PageHeader
      :title="inventaireSelectionne ? inventaireSelectionne.nom : 'Inventaires'"
      :description="inventaireSelectionne ? 'Comptage physique et suivi des écarts de stock.' : 'Planifiez les comptages et consultez leur état d’avancement.'"
      eyebrow="Stocks"
    >
      <template #actions>
        <BaseButton v-if="inventaireSelectionne" variant="secondary" icon="arrowLeft" @click="inventaireSelectionne = null">Retour à la liste</BaseButton>
        <BaseButton v-else icon="plus" @click="afficherFormulaire = true">Nouvel inventaire</BaseButton>
      </template>
    </PageHeader>

    <StatePanel v-if="erreur" state="error" title="Une opération n’a pas abouti" :message="erreur" @retry="inventaireSelectionne ? ouvrirInventaire(inventaireSelectionne) : chargerInventaires()" />
    <Toast :show="Boolean(message)" :message="message" variant="success" @dismiss="message = ''" />

    <template v-if="!inventaireSelectionne">
      <section class="statistiques" aria-label="Indicateurs des inventaires">
        <StatCard title="Total des inventaires" :value="totalInventaires" :loading="chargement" icon="box" />
        <StatCard title="En cours" :value="inventairesEnCours" :loading="chargement" tone="warning" />
        <StatCard title="Inventaires validés" :value="inventairesValides" :loading="chargement" tone="positive" icon="check" />
      </section>

      <section class="section-inventaires" aria-label="Liste des inventaires">
        <SearchFilterBar v-model="recherche" label="Rechercher un inventaire" placeholder="Nom de l’inventaire" :loading="chargement" />
        <DataTable
          :columns="[
            { key: 'nom', label: 'Inventaire' },
            { key: 'date_creation', label: 'Date de création' },
            { key: 'nombre_articles', label: 'Articles', align: 'right' },
            { key: 'statut', label: 'Statut' },
            { key: 'actions', label: 'Action' },
          ]"
          :rows="inventairesFiltres"
          row-key="id"
          caption="Inventaires de stock"
          :loading="chargement"
          empty-title="Aucun inventaire"
          empty-message="Créez un inventaire pour commencer un nouveau comptage."
        >
          <template #cell-nom="{ row }"><strong>{{ row.nom }}</strong></template>
          <template #cell-date_creation="{ row }">{{ formaterDate(row.date_creation) }}</template>
          <template #cell-statut="{ row }"><BaseBadge :variant="row.statut === 'VALIDE' ? 'success' : 'warning'" dot>{{ row.statut === 'VALIDE' ? 'Validé' : 'En cours' }}</BaseBadge></template>
          <template #cell-actions="{ row }"><BaseButton size="sm" variant="secondary" icon="chevronRight" @click="ouvrirInventaire(row)">Ouvrir</BaseButton></template>
        </DataTable>
      </section>
    </template>

    <section v-else class="detail-inventaire" aria-label="Détail de l’inventaire">
      <div v-if="inventaireSelectionne.statut !== 'VALIDE'" class="zone-validation">
        <div><strong>Validation de l’inventaire</strong><p>Les écarts constatés seront appliqués aux stocks.</p></div>
        <BaseButton :loading="chargementValidation" :disabled="chargementDetail" @click="validerInventaire()">Valider l’inventaire</BaseButton>
      </div>
      <StatePanel v-else state="success" title="Inventaire validé" message="Cet inventaire a déjà été validé et les écarts ont été appliqués." />

      <StatePanel v-if="chargementDetail" state="loading" message="Chargement des lignes d’inventaire…" />
      <DataTable
        v-else
        :columns="[
          { key: 'article_reference', label: 'Référence' },
          { key: 'article_nom', label: 'Article' },
          { key: 'stock_theorique', label: 'Stock théorique', align: 'right' },
          { key: 'quantite_comptee', label: 'Quantité comptée', align: 'right' },
          { key: 'ecart', label: 'Écart', align: 'right' },
        ]"
        :rows="lignesInventaire"
        row-key="id"
        caption="Lignes de comptage de l’inventaire"
        empty-title="Aucune ligne à compter"
        empty-message="Cet inventaire ne contient aucune ligne."
      >
        <template #cell-article_reference="{ row }"><strong class="reference">{{ row.article_reference }}</strong></template>
        <template #cell-article_nom="{ row }"><strong>{{ row.article_nom }}</strong></template>
        <template #cell-quantite_comptee="{ row }">
          <div class="champ-comptage">
            <input v-model.number="row.quantite_comptee" type="number" min="0" step="1" :disabled="inventaireSelectionne.statut === 'VALIDE'" :aria-label="'Quantité comptée pour ' + row.article_nom">
            <BaseButton v-if="inventaireSelectionne.statut !== 'VALIDE'" size="sm" variant="secondary" @click="enregistrerComptage(row)">Enregistrer</BaseButton>
          </div>
        </template>
        <template #cell-ecart="{ row }">
          <BaseBadge v-if="row.quantite_comptee !== null" :variant="row.ecart > 0 ? 'success' : row.ecart < 0 ? 'danger' : 'neutral'">{{ row.ecart > 0 ? '+' : '' }}{{ row.ecart }}</BaseBadge>
          <span v-else>À compter</span>
        </template>
      </DataTable>
    </section>

    <BaseModal v-model:open="afficherFormulaire" title="Créer un inventaire" description="Donnez un nom permettant d’identifier ce comptage." size="sm">
      <form class="formulaire-inventaire" @submit.prevent="creerInventaire">
        <FormField label="Nom de l’inventaire" required>
          <template #default="{ id, required }"><input :id="id" v-model="nouveauNom" data-autofocus type="text" maxlength="180" placeholder="Ex. : Inventaire général" :required="required"></template>
        </FormField>
        <div class="actions-formulaire"><BaseButton variant="secondary" :disabled="chargementCreation" @click="afficherFormulaire = false">Annuler</BaseButton><BaseButton type="submit" :loading="chargementCreation">Créer l’inventaire</BaseButton></div>
      </form>
    </BaseModal>

    <ConfirmDialog
      v-model:open="confirmationValidationOuverte"
      title="Valider cet inventaire ?"
      message="Les écarts constatés seront appliqués aux stocks. Cette validation ne pourra pas être répétée."
      confirm-label="Valider l’inventaire"
      :loading="chargementValidation"
      loading-label="Validation…"
      @confirm="validerInventaire(true)"
    />
  </main>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'

defineOptions({ name: 'VueGestionInventaires' })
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
  StatCard,
  Toast,
} from '../components/ui/index.js'
import api from '../services/api'

const inventaires = ref([])
const chargement = ref(false)
const erreur = ref('')
const message = ref('')

const afficherFormulaire = ref(false)
const nouveauNom = ref('')
const chargementCreation = ref(false)

// les variable de recherche
const recherche = ref('')

const totalInventaires = computed(() => inventaires.value.length)

const inventairesEnCours = computed(() =>
  inventaires.value.filter(i => i.statut === 'BROUILLON').length
)

const inventairesValides = computed(() =>
  inventaires.value.filter(i => i.statut === 'VALIDE').length
)

const inventairesFiltres = computed(() => {
  return inventaires.value.filter(inventaire =>
    inventaire.nom.toLowerCase().includes(recherche.value.toLowerCase())
  )
})

const inventaireSelectionne = ref(null)
const lignesInventaire = ref([])
const chargementDetail = ref(false)
const chargementValidation = ref(false)
const confirmationValidationOuverte = ref(false)

// Récupérer les inventaires depuis Django
async function chargerInventaires() {
  chargement.value = true
  erreur.value = ''

  try {
    const reponse = await api.get('inventaires/')

    inventaires.value = Array.isArray(reponse.data)
      ? reponse.data
      : reponse.data.results || []

  } catch (error) {
    console.error(error)
    erreur.value = "Impossible de charger les inventaires."
  } finally {
    chargement.value = false
  }
}

// Créer un nouvel inventaire
async function creerInventaire() {
  if (!nouveauNom.value.trim()) return

  chargementCreation.value = true
  erreur.value = ''
  message.value = ''

  try {
    await api.post('inventaires/', {
      nom: nouveauNom.value.trim()
    })

    nouveauNom.value = ''
    afficherFormulaire.value = false

    message.value = "Inventaire créé avec succès."

    await chargerInventaires()

  } catch (error) {
    console.error(error)
    erreur.value = "Erreur lors de la création de l'inventaire."
  } finally {
    chargementCreation.value = false
  }
}

// Formater la date
function formaterDate(date) {
  return new Date(date).toLocaleDateString('fr-FR')
}

async function ouvrirInventaire(inventaire) {
  inventaireSelectionne.value = inventaire
  chargementDetail.value = true
  erreur.value = ''

  try {
    const reponse = await api.get(`inventaires/${inventaire.id}/`)

    lignesInventaire.value = reponse.data.lignes || []

  } catch (error) {
    console.error(error)
    erreur.value = "Impossible de charger le détail de l'inventaire."
  } finally {
    chargementDetail.value = false
  }
}


// fonction d'enregistrement
async function enregistrerComptage(ligne) {
  if (
    ligne.quantite_comptee === null ||
    ligne.quantite_comptee === '' ||
    !Number.isInteger(ligne.quantite_comptee) ||
    ligne.quantite_comptee < 0
  ) {
    erreur.value = "Saisis une quantité entière supérieure ou égale à zéro."
    return
  }

  erreur.value = ''
  message.value = ''

  try {
    const reponse = await api.patch(
      `lignes-inventaire/${ligne.id}/`,
      {
        quantite_comptee: ligne.quantite_comptee
      }
    )

    Object.assign(ligne, reponse.data)

    message.value = `Comptage de ${ligne.article_nom} enregistré.`

  } catch (error) {
    console.error(error)
    erreur.value = "Impossible d'enregistrer cette quantité."
  }
}


//fonction de validation
async function validerInventaire(confirme = false) {
  const nonComptes = lignesInventaire.value.filter(
    ligne => ligne.quantite_comptee === null
  )

  if (nonComptes.length > 0) {
    erreur.value = `Il reste ${nonComptes.length} article(s) à compter.`
    return
  }

  // L'appel initial contrôle le comptage; seul le dialogue confirmé poursuit vers le POST.
  if (!confirme) {
    confirmationValidationOuverte.value = true
    return
  }

  chargementValidation.value = true
  erreur.value = ''
  message.value = ''

  try {
    const reponse = await api.post(
      `inventaires/${inventaireSelectionne.value.id}/valider/`
    )

    inventaireSelectionne.value = reponse.data.inventaire

    lignesInventaire.value = reponse.data.inventaire.lignes || []

    message.value = reponse.data.message
    confirmationValidationOuverte.value = false

    await chargerInventaires()

  } catch (error) {
    console.error(error)

    erreur.value =
      error.response?.data?.detail ||
      "Impossible de valider cet inventaire."

  } finally {
    chargementValidation.value = false
  }
}

onMounted(() => {
  chargerInventaires()
})
</script>

<style scoped>
.page-inventaires { display: grid; min-width: 0; gap: var(--gf-space-6); }
.statistiques { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr)); gap: var(--gf-space-4); }
.section-inventaires, .detail-inventaire { display: grid; min-width: 0; gap: var(--gf-space-4); padding: var(--gf-space-5); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.zone-validation { display: flex; align-items: center; justify-content: space-between; gap: var(--gf-space-4); padding: var(--gf-space-4); border: 1px solid #d9e9dd; border-radius: var(--gf-radius-sm); background: #f2f8f3; }
.zone-validation strong { color: var(--gf-color-ink); }
.zone-validation p { margin: var(--gf-space-1) 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.reference { color: var(--gf-color-brand-700); }
.champ-comptage { display: flex; min-width: min(100%, 13rem); flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: var(--gf-space-2); }
.champ-comptage input { width: 6rem; min-height: 2.5rem; padding: 0.5rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); text-align: right; }
.champ-comptage input:disabled { background: #f4f6f4; color: var(--gf-color-muted); }
.formulaire-inventaire { display: grid; gap: var(--gf-space-5); }
.actions-formulaire { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: var(--gf-space-2); }
@media (max-width: 47.999rem) { .page-inventaires { gap: var(--gf-space-4); } .section-inventaires, .detail-inventaire { padding: var(--gf-space-3); } .zone-validation { align-items: stretch; flex-direction: column; } .zone-validation :deep(button) { width: 100%; } .champ-comptage { justify-content: flex-end; } .champ-comptage input { flex: 1; width: 4.5rem; } .champ-comptage :deep(button) { flex: 0 0 auto; } .actions-formulaire :deep(button) { flex: 1 1 7rem; } }
</style>
