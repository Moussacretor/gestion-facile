
<template>
  <main class="page-stocks">
    <PageHeader title="Gestion des stocks" description="Consultez les quantités disponibles et suivez chaque mouvement." eyebrow="Stocks">
      <template #actions><BaseButton icon="plus" @click="ouvrirFormulaire()">Nouveau mouvement</BaseButton></template>
    </PageHeader>

    <section class="statistiques" aria-label="Indicateurs de stock">
      <StatCard title="Articles suivis" :value="stocks.length" :loading="chargement" icon="box" />
      <StatCard title="Stocks faibles" :value="stocksFaibles" :loading="chargement" tone="warning" />
      <StatCard title="Ruptures" :value="ruptures" :loading="chargement" tone="danger" />
      <StatCard title="Quantité entrée" :value="formaterNombre(totalEntrees)" :loading="chargementMouvements" tone="positive" />
      <StatCard title="Quantité sortie" :value="formaterNombre(totalSorties)" :loading="chargementMouvements" />
      <StatCard title="Mouvements" :value="nombreMouvements" :loading="chargementMouvements" />
    </section>

    <section class="section-stocks" aria-label="Stocks par article">
      <SearchFilterBar v-model="recherche" label="Rechercher un article" placeholder="Nom ou référence de l’article" :loading="chargement">
        <template #actions><BaseButton variant="secondary" icon="refresh" :loading="chargement" @click="chargerDonnees">Actualiser</BaseButton></template>
      </SearchFilterBar>
      <StatePanel v-if="erreur" state="error" title="Stocks indisponibles" :message="erreur" @retry="chargerDonnees" />
      <DataTable
        v-else
        :columns="[
          { key: 'reference', label: 'Référence' },
          { key: 'nom', label: 'Article' },
          { key: 'unite', label: 'Unité' },
          { key: 'stock_disponible', label: 'Stock disponible', align: 'right' },
          { key: 'stock_minimum', label: 'Stock minimum', align: 'right' },
          { key: 'etat', label: 'État' },
          { key: 'actions', label: 'Action' },
        ]"
        :rows="stocksFiltres"
        row-key="id"
        caption="Stocks disponibles par article"
        :loading="chargement"
        empty-title="Aucun article trouvé"
        empty-message="Ajoutez des articles au catalogue ou modifiez la recherche."
      >
        <template #cell-reference="{ row }"><strong class="reference">{{ row.reference }}</strong></template>
        <template #cell-nom="{ row }"><strong>{{ row.nom }}</strong></template>
        <template #cell-stock_disponible="{ row }"><strong>{{ formaterNombre(row.stock_disponible) }}</strong></template>
        <template #cell-stock_minimum="{ row }">{{ formaterNombre(row.stock_minimum) }}</template>
        <template #cell-etat="{ row }"><BaseBadge :variant="row.etat_stock === 'Rupture' ? 'danger' : row.etat_stock === 'Stock faible' ? 'warning' : row.actif ? 'success' : 'neutral'" dot>{{ libelleEtat(row) }}</BaseBadge></template>
        <template #cell-actions="{ row }"><BaseButton size="sm" variant="secondary" icon="plus" :disabled="row.est_un_service || !row.actif" @click="ouvrirFormulaire(row)">Mouvement</BaseButton></template>
      </DataTable>
    </section>

    <section class="section-stocks historique" aria-label="Historique des mouvements">
      <PageHeader title="Historique des mouvements" description="Entrées, sorties et corrections d’inventaire enregistrées." />
      <SearchFilterBar v-model="rechercheMouvement" label="Rechercher dans l’historique" placeholder="Nom ou référence d’article" :loading="chargementMouvements">
        <template #filters="{ disabled }">
          <label class="filtre-stock">Type
            <select v-model="filtreTypeMouvement" :disabled="disabled"><option value="TOUS">Tous les mouvements</option><option value="ENTREE">Entrées uniquement</option><option value="SORTIE">Sorties uniquement</option><option value="CORRECTION">Corrections d’inventaire</option></select>
          </label>
          <label class="filtre-stock">Du<input v-model="dateDebut" type="date" :disabled="disabled"></label>
          <label class="filtre-stock">Au<input v-model="dateFin" type="date" :disabled="disabled"></label>
        </template>
      </SearchFilterBar>
      <DataTable
        :columns="[
          { key: 'date_mouvement', label: 'Date' },
          { key: 'article_reference', label: 'Référence' },
          { key: 'article_nom', label: 'Article' },
          { key: 'type', label: 'Type' },
          { key: 'quantite', label: 'Quantité', align: 'right' },
          { key: 'motif', label: 'Motif' },
        ]"
        :rows="mouvementsFiltres"
        row-key="id"
        caption="Historique des mouvements de stock"
        :loading="chargementMouvements"
        empty-title="Aucun mouvement trouvé"
        empty-message="Aucun mouvement ne correspond à la recherche et aux filtres."
      >
        <template #cell-date_mouvement="{ row }">{{ formaterDate(row.date_mouvement) }}</template>
        <template #cell-article_reference="{ row }"><strong class="reference">{{ row.article_reference }}</strong></template>
        <template #cell-article_nom="{ row }"><strong>{{ row.article_nom }}</strong></template>
        <template #cell-type="{ row }">
          <BaseBadge :variant="row.type_mouvement === 'ENTREE' ? 'success' : 'warning'">
            {{ (row.motif || '').toLowerCase().startsWith('correction inventaire') ? (row.type_mouvement === 'ENTREE' ? 'Correction positive' : 'Correction négative') : row.type_mouvement_libelle }}
          </BaseBadge>
        </template>
        <template #cell-quantite="{ row }">{{ formaterNombre(row.quantite) }}</template>
        <template #cell-motif="{ row }">{{ row.motif || '—' }}</template>
      </DataTable>
    </section>

    <BaseModal v-model:open="formulaireOuvert" title="Nouveau mouvement de stock" description="Choisissez l’article et le mouvement à enregistrer." size="md">
      <form class="formulaire-stock" @submit.prevent="enregistrerMouvement">
        <FormField label="Article" required>
          <template #default="{ id, required }">
            <select :id="id" v-model="formulaire.article" data-autofocus :required="required"><option value="" disabled>Choisir un article</option><option v-for="article in articlesPhysiques" :key="article.id" :value="String(article.id)">{{ article.reference }} — {{ article.nom }} (stock : {{ formaterNombre(article.stock_disponible) }})</option></select>
          </template>
        </FormField>
        <FormField label="Type de mouvement" required>
          <template #default="{ id, required }"><select :id="id" v-model="formulaire.type_mouvement" :required="required"><option value="ENTREE">Entrée de stock</option><option value="SORTIE">Sortie de stock</option></select></template>
        </FormField>
        <FormField label="Quantité" required>
          <template #default="{ id, required }"><input :id="id" v-model="formulaire.quantite" type="number" min="1" step="1" :required="required"></template>
        </FormField>
        <FormField label="Motif">
          <template #default="{ id }"><input :id="id" v-model.trim="formulaire.motif" maxlength="200" placeholder="Livraison, vente, perte…"></template>
        </FormField>
        <p v-if="articleSelectionne" class="info-stock">Stock actuel : <strong>{{ formaterNombre(articleSelectionne.stock_disponible) }} {{ articleSelectionne.unite }}</strong></p>
        <p v-if="erreurFormulaire" class="erreur-formulaire" role="alert">{{ erreurFormulaire }}</p>
        <div class="actions-formulaire"><BaseButton variant="secondary" :disabled="enregistrement" @click="fermerFormulaire">Annuler</BaseButton><BaseButton type="submit" :loading="enregistrement">Enregistrer le mouvement</BaseButton></div>
      </form>
    </BaseModal>
    <Toast :show="Boolean(message)" :message="message" :variant="typeMessage === 'erreur' ? 'error' : 'success'" @dismiss="message = ''" />
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'

defineOptions({ name: 'VueGestionStocks' })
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
import api from '../services/api'

const stocks = ref([])
const mouvements = ref([])
const recherche = ref('')
// Filtres de l'historique
const rechercheMouvement = ref('')
const filtreTypeMouvement = ref('TOUS')
const dateDebut = ref('')
const dateFin = ref('')

const chargement = ref(false)
const chargementMouvements = ref(false)
const enregistrement = ref(false)

const erreur = ref('')
const erreurFormulaire = ref('')
const message = ref('')
const typeMessage = ref('succes')

const formulaireOuvert = ref(false)

const formulaire = ref({
  article: '',
  type_mouvement: 'ENTREE',
  quantite: '',
  motif: '',
})

// Statistiques des mouvements de stock
const totalEntrees = computed(() =>
  mouvements.value
    .filter((m) => m.type_mouvement === 'ENTREE')
    .reduce((total, m) => total + Number(m.quantite), 0)
)

const totalSorties = computed(() =>
  mouvements.value
    .filter((m) => m.type_mouvement === 'SORTIE')
    .reduce((total, m) => total + Number(m.quantite), 0)
)

const nombreMouvements = computed(() => mouvements.value.length)

const articlesPhysiques = computed(() =>
  stocks.value.filter((article) => !article.est_un_service && article.actif),
)

const stocksFiltres = computed(() => {
  const terme = recherche.value.trim().toLowerCase()

  if (!terme) return stocks.value

  return stocks.value.filter((article) =>
    `${article.reference} ${article.nom}`.toLowerCase().includes(terme),
  )
})

// Historique filtré
const mouvementsFiltres = computed(() => {
  return mouvements.value.filter((mouvement) => {
    const terme = rechercheMouvement.value.trim().toLowerCase()

    const correspondRecherche =
      !terme ||
      `${mouvement.article_nom || ''} ${mouvement.article_reference || ''}`
        .toLowerCase()
        .includes(terme)

    const estCorrection = (mouvement.motif || '')
      .toLowerCase()
      .startsWith('correction inventaire')

    const correspondType =
      filtreTypeMouvement.value === 'TOUS' ||
      (filtreTypeMouvement.value === 'CORRECTION' && estCorrection) ||
      (
        filtreTypeMouvement.value === 'ENTREE' &&
        mouvement.type_mouvement === 'ENTREE' &&
        !estCorrection
      ) ||
      (
        filtreTypeMouvement.value === 'SORTIE' &&
        mouvement.type_mouvement === 'SORTIE' &&
        !estCorrection
      )
    const dateMouvement = new Date(mouvement.date_mouvement)

    const debut = dateDebut.value
      ? new Date(`${dateDebut.value}T00:00:00`)
      : null

    const fin = dateFin.value
      ? new Date(`${dateFin.value}T23:59:59`)
      : null

    const correspondDate =
      (!debut || dateMouvement >= debut) &&
      (!fin || dateMouvement <= fin)

    return correspondRecherche && correspondType && correspondDate
  })
})

const stocksFaibles = computed(() =>
  stocks.value.filter((article) => {
    if (article.est_un_service || !article.actif) return false

    return (
      Number(article.stock_disponible) > 0 &&
      Number(article.stock_disponible) <= Number(article.stock_minimum)
    )
  }).length,
)

const ruptures = computed(() =>
  stocks.value.filter((article) => {
    if (article.est_un_service || !article.actif) return false

    return Number(article.stock_disponible) <= 0
  }).length,
)

const articleSelectionne = computed(() =>
  stocks.value.find(
    (article) => String(article.id) === formulaire.value.article,
  ),
)

function formaterNombre(valeur) {
  return new Intl.NumberFormat('fr-FR', {
    maximumFractionDigits: 2,
  }).format(Number(valeur || 0))
}

function formaterDate(date) {
  if (!date) return '—'

  return new Date(date).toLocaleString('fr-FR', {
    dateStyle: 'short',
    timeStyle: 'short',
  })
}

function libelleEtat(article) {
  if (!article.actif) return 'Inactif'

  const stock = Number(article.stock_disponible)
  const minimum = Number(article.stock_minimum)

  if (stock <= 0) return 'Rupture'
  if (stock <= minimum) return 'Stock faible'

  return 'Disponible'
}

async function chargerStocks() {
  const reponse = await api.get('articles/')
  stocks.value = Array.isArray(reponse.data)
    ? reponse.data
    : reponse.data.results || []
}

async function chargerMouvements() {
  chargementMouvements.value = true

  try {
    const reponse = await api.get('mouvements-stock/')
    mouvements.value = Array.isArray(reponse.data)
      ? reponse.data
      : reponse.data.results || []
  } catch {
    afficherMessage("Impossible de charger l'historique.", 'erreur')
  } finally {
    chargementMouvements.value = false
  }
}

async function chargerDonnees() {
  chargement.value = true
  erreur.value = ''

  try {
    await Promise.all([chargerStocks(), chargerMouvements()])
  } catch {
    erreur.value =
      "Impossible de charger les stocks. Vérifie que Django fonctionne."
  } finally {
    chargement.value = false
  }
}

function ouvrirFormulaire(article = null) {
  formulaire.value = {
    article: article ? String(article.id) : '',
    type_mouvement: 'ENTREE',
    quantite: '',
    motif: '',
  }

  erreurFormulaire.value = ''
  formulaireOuvert.value = true
}

function fermerFormulaire() {
  formulaireOuvert.value = false
  erreurFormulaire.value = ''
}

async function enregistrerMouvement() {
  if (enregistrement.value) return

  enregistrement.value = true
  erreurFormulaire.value = ''

  try {
    await api.post('mouvements-stock/', {
      article: Number(formulaire.value.article),
      type_mouvement: formulaire.value.type_mouvement,
      quantite: formulaire.value.quantite,
      motif: formulaire.value.motif,
    })

    fermerFormulaire()
    afficherMessage('Mouvement de stock enregistré avec succès.')

    await chargerDonnees()
  } catch (e) {
    const donnees = e.response?.data

    if (donnees && typeof donnees === 'object') {
      erreurFormulaire.value = Object.entries(donnees)
        .map(([champ, details]) => {
          const texte = Array.isArray(details)
            ? details.join(', ')
            : typeof details === 'object'
              ? JSON.stringify(details)
              : String(details)

          return `${champ} : ${texte}`
        })
        .join(' | ')
    } else {
      erreurFormulaire.value =
        "Échec de l'enregistrement. Vérifie la connexion avec Django."
    }
  } finally {
    enregistrement.value = false
  }
}

function afficherMessage(texte, type = 'succes') {
  message.value = texte
  typeMessage.value = type

  window.setTimeout(() => {
    message.value = ''
  }, 4000)
}

onMounted(chargerDonnees)
</script>

<style scoped>
.page-stocks { display: grid; min-width: 0; gap: var(--gf-space-6); }
.statistiques { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 10.5rem), 1fr)); gap: var(--gf-space-3); }
.section-stocks { display: grid; min-width: 0; gap: var(--gf-space-4); padding: var(--gf-space-5); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.section-stocks :deep(.page-header) { margin-bottom: 0; }
.filtre-stock { display: grid; min-width: min(100%, 9rem); gap: var(--gf-space-1); color: var(--gf-color-muted); font-size: var(--gf-text-xs); font-weight: 650; }
.filtre-stock input, .filtre-stock select { width: 100%; }
.reference { color: var(--gf-color-brand-700); }
.formulaire-stock { display: grid; gap: var(--gf-space-4); }
.info-stock { margin: 0; padding: var(--gf-space-3); border-radius: var(--gf-radius-sm); background: var(--gf-color-brand-100); color: var(--gf-color-brand-800); font-size: var(--gf-text-sm); }
.erreur-formulaire { margin: 0; color: var(--gf-color-danger); font-size: var(--gf-text-sm); overflow-wrap: anywhere; }
.actions-formulaire { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: var(--gf-space-2); padding-top: var(--gf-space-2); }
@media (max-width: 47.999rem) { .page-stocks { gap: var(--gf-space-4); } .section-stocks { padding: var(--gf-space-3); } .actions-formulaire :deep(button) { flex: 1 1 8rem; } }
</style>

