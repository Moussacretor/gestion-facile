<template>
  <div class="graphique-comparaison">
    <div class="graphique-entete">
      <div>
        <h3>Comparaison ventes et achats</h3>
        <p>Évolution sur les six derniers mois</p>
      </div>

      <span class="badge-periode">6 mois</span>
    </div>

    <div class="graphique-contenu">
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
  }
})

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
      grid: {
        display: false
      }
    }
  }
}
</script>


<style scoped>
.graphique-comparaison {
  background: #ffffff;
  border-radius: 16px;
  padding: 22px;
  border: 1px solid #e5e7eb;
  box-shadow: 0 3px 12px rgba(0, 0, 0, 0.04);
}

.graphique-entete {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.graphique-entete h3 {
  font-size: 17px;
  color: #1f2937;
  margin: 0 0 6px;
}

.graphique-entete p {
  font-size: 13px;
  color: #6b7280;
  margin: 0;
}

.badge-periode {
  background: #dcfce7;
  color: #15803d;
  padding: 7px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.graphique-contenu {
  position: relative;
  height: 300px;
}

@media (max-width: 600px) {
  .graphique-comparaison {
    padding: 15px;
  }

  .graphique-contenu {
    height: 240px;
  }
}
</style>