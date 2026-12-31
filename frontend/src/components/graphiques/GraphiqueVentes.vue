<template>
  <div class="graphique-ventes">
    <div class="graphique-entete">
      <div>
        <h3>Évolution des ventes</h3>
        <p>Chiffre d'affaires des 30 derniers jours</p>
      </div>

      <BaseBadge variant="info">30 jours</BaseBadge>
    </div>

    <p v-if="chargement" class="etat-graphique" role="status">Chargement des ventes…</p>
    <p v-else-if="erreur" class="etat-graphique erreur-graphique" role="alert">{{ erreur }}</p>
    <p v-else-if="!aDesVentes" class="etat-graphique">Aucune vente enregistrée sur les 30 derniers jours.</p>
    <div v-else class="graphique-contenu">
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
import BaseBadge from '../ui/BaseBadge.vue'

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
  },
  chargement: { type: Boolean, default: false },
  erreur: { type: String, default: '' },
})

const FUSEAU_METIER = 'Africa/Bamako'

function cleDateMetier(date) {
  const parties = new Intl.DateTimeFormat('en-CA', {
    timeZone: FUSEAU_METIER,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(date)
  const obtenir = type => parties.find(partie => partie.type === type)?.value
  return `${obtenir('year')}-${obtenir('month')}-${obtenir('day')}`
}

// Prépare les 30 jours calendaires de Bamako en regroupant les ventes en un seul passage.
const jours = computed(() => {
  const aujourdHui = cleDateMetier(new Date())
  const [annee, mois, jour] = aujourdHui.split('-').map(Number)
  const indexParDate = new Map()
  const resultat = []

  for (let i = 29; i >= 0; i--) {
    const date = new Date(Date.UTC(annee, mois - 1, jour - i))
    const dateISO = date.toISOString().slice(0, 10)

    indexParDate.set(dateISO, resultat.length)
    resultat.push({
      date: dateISO,
      montant: 0
    })
  }

  // Les dates API sont converties dans le fuseau métier avant agrégation.
  props.ventes.forEach(vente => {
    const date = new Date(vente.date_vente)
    if (Number.isNaN(date.getTime())) return
    const dateISO = cleDateMetier(date)
    const index = indexParDate.get(dateISO)
    if (index !== undefined) resultat[index].montant += Number(vente.montant_total) || 0
  })

  return resultat
})

const aDesVentes = computed(() => jours.value.some(jour => jour.montant > 0))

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
      ticks: { autoSkip: true, maxTicksLimit: 6, maxRotation: 0 },
      grid: {
        display: false
      }
    }
  }
}
</script>

<style scoped>
.graphique-ventes { min-width: 0; padding: var(--gf-space-5); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.graphique-entete { display: flex; min-width: 0; align-items: flex-start; justify-content: space-between; gap: var(--gf-space-3); margin-bottom: var(--gf-space-4); }
.graphique-entete h3 { margin: 0; color: var(--gf-color-ink); font-size: var(--gf-text-md); }
.graphique-entete p { margin: var(--gf-space-1) 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.graphique-contenu { position: relative; width: 100%; height: clamp(13rem, 30vw, 19rem); }
.etat-graphique { display: grid; min-height: 10rem; place-items: center; padding: var(--gf-space-5); color: var(--gf-color-muted); text-align: center; }
.erreur-graphique { color: var(--gf-color-danger); }
@media (max-width: 48rem) { .graphique-ventes { padding: var(--gf-space-4); } .graphique-contenu { height: 14rem; } }
</style>
