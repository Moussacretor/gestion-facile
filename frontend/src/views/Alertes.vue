<template>
  <main class="page-alertes">
    <PageHeader title="Alertes de stock" description="Repérez les produits à réapprovisionner avant une rupture." eyebrow="Stocks">
      <template #actions><BaseButton variant="secondary" icon="refresh" :loading="chargement" @click="chargerArticles">Actualiser</BaseButton></template>
    </PageHeader>

    <section class="statistiques" aria-label="Résumé des alertes">
      <StatCard title="Ruptures" :value="nombreRuptures" :loading="chargement" tone="danger" icon="warning" />
      <StatCard title="Stocks faibles" :value="nombreStocksFaibles" :loading="chargement" tone="warning" icon="box" />
      <StatCard title="Total des alertes" :value="articlesEnAlerte.length" :loading="chargement" icon="info" />
    </section>

    <section class="section-alertes" aria-label="Liste des alertes">
      <SearchFilterBar v-model="recherche" label="Rechercher un article en alerte" placeholder="Référence ou nom de l’article" :loading="chargement">
        <template #filters="{ disabled }">
          <label class="filtre-alerte">Type d’alerte
            <select v-model="filtre" :disabled="disabled"><option value="TOUTES">Toutes les alertes</option><option value="Rupture">Ruptures de stock</option><option value="Stock faible">Stocks faibles</option></select>
          </label>
        </template>
      </SearchFilterBar>

      <StatePanel v-if="erreur" state="error" title="Alertes indisponibles" :message="erreur" @retry="chargerArticles" />
      <DataTable
        v-else
        :columns="[
          { key: 'reference', label: 'Référence' },
          { key: 'nom', label: 'Article' },
          { key: 'stock_disponible', label: 'Stock disponible', align: 'right' },
          { key: 'stock_minimum', label: 'Seuil minimum', align: 'right' },
          { key: 'etat_stock', label: 'État' },
        ]"
        :rows="articlesEnAlerteFiltres"
        row-key="id"
        caption="Articles nécessitant une attention"
        :loading="chargement"
        empty-title="Aucune alerte à afficher"
        empty-message="Aucun article ne correspond aux alertes et filtres sélectionnés."
      >
        <template #cell-reference="{ row }"><strong class="reference">{{ row.reference }}</strong></template>
        <template #cell-nom="{ row }"><strong>{{ row.nom }}</strong></template>
        <template #cell-stock_disponible="{ row }">{{ row.stock_disponible }} {{ row.unite }}</template>
        <template #cell-stock_minimum="{ row }">{{ row.stock_minimum }} {{ row.unite }}</template>
        <template #cell-etat_stock="{ row }"><BaseBadge :variant="row.etat_stock === 'Rupture' ? 'danger' : 'warning'" dot>{{ row.etat_stock }}</BaseBadge></template>
      </DataTable>
    </section>
  </main>
</template>

<script setup>
defineOptions({ name: 'VueAlertesStock' })

import { ref, computed, onMounted } from 'vue'
import {
  BaseBadge,
  BaseButton,
  DataTable,
  PageHeader,
  SearchFilterBar,
  StatePanel,
  StatCard,
} from '../components/ui/index.js'
import api from '../services/api'

const articles = ref([])
const recherche = ref('')
const filtre = ref('TOUTES')
const chargement = ref(false)
const erreur = ref('')

const articlesEnAlerte = computed(() => {
  return articles.value.filter((article) => {
    if (!article.actif || article.est_un_service) {
      return false
    }

    return (
      article.etat_stock === 'Rupture' ||
      article.etat_stock === 'Stock faible'
    )
  })
})

const nombreRuptures = computed(() => {
  return articlesEnAlerte.value.filter(
    (article) => article.etat_stock === 'Rupture',
  ).length
})

const nombreStocksFaibles = computed(() => {
  return articlesEnAlerte.value.filter(
    (article) => article.etat_stock === 'Stock faible',
  ).length
})

const articlesEnAlerteFiltres = computed(() => {
  const terme = recherche.value.trim().toLowerCase()

  return articlesEnAlerte.value.filter((article) => {
    const correspondRecherche =
      `${article.reference} ${article.nom}`
        .toLowerCase()
        .includes(terme)

    const correspondFiltre =
      filtre.value === 'TOUTES' ||
      article.etat_stock === filtre.value

    return correspondRecherche && correspondFiltre
  })
})

async function chargerArticles() {
  chargement.value = true
  erreur.value = ''

  try {
    const reponse = await api.get('articles/')

    articles.value = Array.isArray(reponse.data)
      ? reponse.data
      : reponse.data.results || []
  } catch {
    erreur.value =
      "Impossible de charger les alertes. Vérifie que Django fonctionne."
  } finally {
    chargement.value = false
  }
}

onMounted(chargerArticles)
</script>

<style scoped>
.page-alertes { display: grid; min-width: 0; gap: var(--gf-space-6); }
.statistiques { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr)); gap: var(--gf-space-4); }
.section-alertes { display: grid; min-width: 0; gap: var(--gf-space-4); padding: var(--gf-space-5); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.filtre-alerte { display: grid; min-width: min(100%, 12rem); gap: var(--gf-space-1); color: var(--gf-color-muted); font-size: var(--gf-text-xs); font-weight: 650; }
.filtre-alerte select { width: 100%; }
.reference { color: var(--gf-color-brand-700); }
@media (max-width: 47.999rem) { .page-alertes { gap: var(--gf-space-4); } .section-alertes { padding: var(--gf-space-3); } }
</style>
