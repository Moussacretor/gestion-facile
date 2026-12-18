<template>
  <div class="graphique-ventes">
    <div class="graphique-entete">
      <div>
        <h3>Évolution des ventes</h3>
        <p>Chiffre d'affaires des 30 derniers jours</p>
      </div>

      <span class="badge-periode">30 jours</span>
    </div>

    <div class="graphique-contenu">
      <Line
        :data="donneesGraphique"
        :options="optionsGraphique"
      />
    </div>
  </div>
</template>




<script setup>
import { computed } from 'vue'
import { Line } from 'vue-chartjs'

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

// Données reçues depuis la page d'accueil
const props = defineProps({
  ventes: {
    type: Array,
    default: () => []
  }
})

// Préparer les 30 derniers jours
const jours = computed(() => {
  const resultat = []
  const aujourdHui = new Date()

  for (let i = 29; i >= 0; i--) {
    const date = new Date(aujourdHui)
    date.setDate(aujourdHui.getDate() - i)

    const dateISO = [
      date.getFullYear(),
      String(date.getMonth() + 1).padStart(2, '0'),
      String(date.getDate()).padStart(2, '0')
    ].join('-')

    resultat.push({
      date: dateISO,
      montant: 0
    })
  }

  // Regrouper les ventes par jour
  props.ventes.forEach(vente => {
    const date = new Date(vente.date_vente)

    const dateISO = [
      date.getFullYear(),
      String(date.getMonth() + 1).padStart(2, '0'),
      String(date.getDate()).padStart(2, '0')
    ].join('-')

    const jour = resultat.find(item => item.date === dateISO)

    if (jour) {
      jour.montant += Number(vente.montant_total) || 0
    }
  })

  return resultat
})

// Données du graphique
const donneesGraphique = computed(() => ({
  labels: jours.value.map(jour => {
    const [, mois, jourMois] = jour.date.split('-')
    return `${jourMois}/${mois}`
  }),

  datasets: [
    {
      label: 'Chiffre d’affaires (FCFA)',
      data: jours.value.map(jour => jour.montant),
      borderColor: '#16a34a',
      backgroundColor: 'rgba(22, 163, 74, 0.12)',
      borderWidth: 3,
      pointRadius: 3,
      pointHoverRadius: 6,
      fill: true,
      tension: 0.4
    }
  ]
}))

// Options d'affichage
const optionsGraphique = {
  responsive: true,
  maintainAspectRatio: false,

  plugins: {
    legend: {
      display: false
    },

    tooltip: {
      callbacks: {
        label(context) {
          return new Intl.NumberFormat('fr-FR').format(context.raw) + ' FCFA'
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
.graphique-ventes {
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
  .graphique-ventes {
    padding: 15px;
  }

  .graphique-contenu {
    height: 240px;
  }
}
</style>