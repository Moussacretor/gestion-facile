<template>
  <div class="graphique-comparaison">
    <div class="graphique-entete">
      <div>
        <h3>Comparaison ventes et achats</h3>
        <p>Évolution sur les six derniers mois</p>
      </div>

      <BaseBadge variant="info">6 mois</BaseBadge>
    </div>

    <p v-if="chargement" class="etat-graphique" role="status">Chargement des ventes et des achats…</p>
    <p v-else-if="erreur" class="etat-graphique erreur-graphique" role="alert">{{ erreur }}</p>
    <p v-else-if="!aDesOperations" class="etat-graphique">Aucune vente ni aucun achat sur les six derniers mois.</p>
    <div v-else class="graphique-contenu">
      <Bar
        :data="donneesGraphique"
        :options="optionsGraphique"
      />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import BaseBadge from '../ui/BaseBadge.vue'

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend
} from 'chart.js'

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend
)

const props = defineProps({
  donnees: {
    type: Array,
    default: () => []
  },
  chargement: { type: Boolean, default: false },
  erreur: { type: String, default: '' },
})

const aDesOperations = computed(() => props.donnees.some(mois => mois.ventes > 0 || mois.achats > 0))

const donneesGraphique = computed(() => ({
  labels: props.donnees.map(item => item.nom),

  datasets: [
    {
      label: 'Ventes',
      data: props.donnees.map(item => item.ventes),
      backgroundColor: '#16a34a',
      borderRadius: 6
    },
    {
      label: 'Achats',
      data: props.donnees.map(item => item.achats),
      backgroundColor: '#f59e0b',
      borderRadius: 6
    }
  ]
}))

const optionsGraphique = {
  responsive: true,
  maintainAspectRatio: false,

  plugins: {
    legend: {
      position: 'top'
    },

    tooltip: {
      callbacks: {
        label(context) {
          return context.dataset.label + ' : ' +
            new Intl.NumberFormat('fr-FR').format(context.raw) +
            ' FCFA'
        }
      }
    }
  },

  scales: {
    y: {
      beginAtZero: true,
      ticks: {
        callback(value) {
          return new Intl.NumberFormat('fr-FR').format(value)
        }
      }
    },

    x: {
      ticks: { autoSkip: true, maxTicksLimit: 6, maxRotation: 0 },
      grid: {
        display: false
      }
    }
  }
}
</script>


<style scoped>
.graphique-comparaison { min-width: 0; padding: var(--gf-space-5); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.graphique-entete { display: flex; min-width: 0; align-items: flex-start; justify-content: space-between; gap: var(--gf-space-3); margin-bottom: var(--gf-space-4); }
.graphique-entete h3 { margin: 0; color: var(--gf-color-ink); font-size: var(--gf-text-md); }
.graphique-entete p { margin: var(--gf-space-1) 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.graphique-contenu { position: relative; width: 100%; height: clamp(13rem, 30vw, 19rem); }
.etat-graphique { display: grid; min-height: 10rem; place-items: center; padding: var(--gf-space-5); color: var(--gf-color-muted); text-align: center; }
.erreur-graphique { color: var(--gf-color-danger); }
@media (max-width: 48rem) { .graphique-comparaison { padding: var(--gf-space-4); } .graphique-contenu { height: 14rem; } }
</style>
