<template>
  <main class="dashboard-page">
    <PageHeader title="Tableau de bord" eyebrow="Gestion commerciale" :description="dateDuJour" />

    <section class="dashboard-section dashboard-section--focus" aria-labelledby="titre-synthese">
      <div class="section-heading"><div><p class="section-eyebrow">À suivre aujourd’hui</p><h2 id="titre-synthese">Activité et engagements</h2></div></div>
      <div class="dashboard-kpis">
        <StatCard title="Ventes du jour" :value="valeurActivite(ventesDuJour, chargementActivite, erreurActivite)" description="Depuis minuit, heure de Bamako" icon="sales" :loading="chargementActivite" />
        <StatCard title="Ventes du mois" :value="valeurActivite(ventesDuMois, chargementActivite, erreurActivite)" description="Chiffre d’affaires du mois en cours" icon="calendar" :loading="chargementActivite" />
        <StatCard title="Achats du mois" :value="valeurActivite(achatsDuMois, chargementActivite, erreurActivite)" description="Approvisionnements enregistrés" icon="purchase" :loading="chargementActivite" />
        <StatCard title="Créances clients" :value="valeurActivite(creancesClients, chargementActivite, erreurActivite)" description="Reste à recevoir sur les ventes" icon="user" tone="warning" :loading="chargementActivite" />
        <StatCard title="Dettes fournisseurs" :value="valeurActivite(dettesFournisseurs, chargementActivite, erreurActivite)" description="Reste à payer sur les achats" icon="purchase" tone="danger" :loading="chargementActivite" />
      </div>
      <StatePanel v-if="erreurActivite" state="error" title="Activité commerciale indisponible" :message="erreurActivite" @retry="chargerActivite" />
      <StatePanel v-else-if="!chargementActivite && ventes.length === 0 && achats.length === 0" state="empty" title="Aucune activité commerciale" message="Les indicateurs apparaîtront après l’enregistrement de ventes ou d’achats." />
    </section>

    <section class="dashboard-section" aria-labelledby="titre-tresorerie">
      <div class="section-heading"><div><p class="section-eyebrow">Liquidités</p><h2 id="titre-tresorerie">Trésorerie</h2></div><RouterLink class="dashboard-link" to="/tresorerie">Ouvrir la trésorerie</RouterLink></div>
      <StatePanel v-if="chargementTresorerie" state="loading" message="Chargement des comptes et soldes…" />
      <StatePanel v-else-if="erreurTresorerie" state="error" title="Trésorerie indisponible" :message="erreurTresorerie" @retry="chargerTresorerie" />
      <StatePanel v-else-if="!resumeTresorerie?.comptes.length" state="empty" title="Aucun compte configuré" message="Ajoutez un compte pour consulter les soldes réels."><template #actions><RouterLink class="dashboard-link" to="/tresorerie">Configurer les comptes</RouterLink></template></StatePanel>
      <div v-else class="dashboard-kpis dashboard-kpis--cash">
        <StatCard title="Solde total" :value="fcfa(resumeTresorerie.solde_total)" description="Tous les comptes" icon="wallet" tone="positive" />
        <StatCard v-for="type in typesCompte" :key="type.code" :title="type.label" :value="compteParType(type.code) ? fcfa(compteParType(type.code).solde) : 'Non configuré'" :description="compteParType(type.code)?.nom || 'Aucun compte de ce type'" icon="wallet" />
        <StatCard title="Total des entrées" :value="fcfa(resumeTresorerie.total_entrees)" description="Écritures du journal" icon="check" tone="positive" />
        <StatCard title="Total des sorties" :value="fcfa(resumeTresorerie.total_sorties)" description="Écritures du journal" icon="arrowRight" tone="warning" />
      </div>
    </section>

    <section class="dashboard-section" aria-labelledby="titre-stock">
      <div class="section-heading"><div><p class="section-eyebrow">Disponibilité</p><h2 id="titre-stock">État du stock</h2></div><RouterLink class="dashboard-link" to="/stocks">Consulter les stocks</RouterLink></div>
      <StatePanel v-if="chargementArticles" state="loading" message="Chargement des articles et quantités…" />
      <StatePanel v-else-if="erreurArticles" state="error" title="Données de stock indisponibles" :message="erreurArticles" @retry="chargerArticles" />
      <StatePanel v-else-if="articles.length === 0" state="empty" title="Aucun article enregistré" message="Les indicateurs de stock apparaîtront après l’ajout d’articles." />
      <div v-else class="dashboard-kpis">
        <StatCard title="Articles suivis" :value="articlesEnregistres" description="Articles actifs, hors services" icon="box" />
        <StatCard title="Disponibles" :value="articlesDisponibles" description="Stock supérieur à zéro" icon="check" tone="positive" />
        <StatCard title="En rupture" :value="articlesEnRupture" description="Stock nul ou négatif" icon="warning" tone="danger" />
        <StatCard title="Sous le seuil" :value="articlesEnAlerte" description="Articles à réapprovisionner" icon="warning" tone="warning" />
        <StatCard title="Valeur du stock" :value="fcfa(valeurTotaleStock)" description="Valorisation au coût d’achat initial" icon="wallet" />
      </div>
    </section>

    <section class="dashboard-section" aria-labelledby="titre-mouvements">
      <div class="section-heading"><div><p class="section-eyebrow">Activité récente</p><h2 id="titre-mouvements">Mouvements de stock</h2></div><RouterLink class="dashboard-link" to="/stocks">Ouvrir l’historique</RouterLink></div>
      <StatePanel v-if="chargementMouvements" state="loading" message="Chargement des mouvements…" />
      <StatePanel v-else-if="erreurMouvements" state="error" title="Mouvements indisponibles" :message="erreurMouvements" @retry="chargerMouvements" />
      <StatePanel v-else-if="mouvements.length === 0" state="empty" title="Aucun mouvement enregistré" message="Les entrées et sorties de stock apparaîtront dans cette section." />
      <template v-else>
        <div class="dashboard-kpis dashboard-kpis--movement">
          <StatCard title="Nombre d’entrées" :value="nombreEntrees" icon="arrowRight" tone="positive" />
          <StatCard title="Nombre de sorties" :value="nombreSorties" icon="arrowLeft" tone="warning" />
          <StatCard title="Quantité entrée" :value="quantiteEntree" description="Unités enregistrées" icon="box" />
          <StatCard title="Quantité sortie" :value="quantiteSortie" description="Unités enregistrées" icon="box" />
        </div>
        <DataTable :columns="colonnesMouvements" :rows="derniersMouvements" row-key="id" caption="Cinq mouvements de stock les plus récents" empty-title="Aucun mouvement" empty-message="Aucun mouvement de stock n’est disponible.">
          <template #cell-date_mouvement="{ row }">{{ formaterDateMouvement(row.date_mouvement) }}</template>
          <template #cell-type_mouvement_libelle="{ row }"><BaseBadge :variant="row.type_mouvement === 'ENTREE' ? 'success' : 'warning'" dot>{{ row.type_mouvement_libelle }}</BaseBadge></template>
          <template #cell-quantite="{ row }"><strong>{{ row.quantite }}</strong></template>
        </DataTable>
      </template>
    </section>

    <section class="dashboard-section" aria-labelledby="titre-graphiques">
      <div class="section-heading"><div><p class="section-eyebrow">Tendances</p><h2 id="titre-graphiques">Évolution commerciale</h2><p class="section-description">Montants issus des ventes et achats réels enregistrés.</p></div></div>
      <GraphiqueVentes :ventes="ventes" :chargement="chargementActivite" :erreur="erreurActivite" />
      <GraphiqueComparaison :donnees="comparaisonMensuelle" :chargement="chargementActivite" :erreur="erreurActivite" />
    </section>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '../services/api'
import GraphiqueComparaison from '../components/graphiques/GraphiqueComparaison.vue'
import GraphiqueVentes from '../components/graphiques/GraphiqueVentes.vue'
import PageHeader from '../components/ui/PageHeader.vue'
import BaseBadge from '../components/ui/BaseBadge.vue'
import StatCard from '../components/ui/StatCard.vue'
import StatePanel from '../components/ui/StatePanel.vue'
import DataTable from '../components/ui/DataTable.vue'

defineOptions({ name: 'VueDuTableauDeBord' })

const FUSEAU_METIER = 'Africa/Bamako'
const ventes = ref([])
const achats = ref([])
const articles = ref([])
const mouvements = ref([])
const chargementActivite = ref(true)
const chargementArticles = ref(true)
const chargementMouvements = ref(true)
const erreurActivite = ref('')
const erreurArticles = ref('')
const erreurMouvements = ref('')
const resumeTresorerie = ref(null)
const chargementTresorerie = ref(true)
const erreurTresorerie = ref('')
const typesCompte = [
  { code: 'CAISSE', label: 'Caisse' },
  { code: 'BANQUE', label: 'Banque' },
  { code: 'MOBILE_MONEY', label: 'Mobile Money' },
]
const colonnesMouvements = [
  { key: 'date_mouvement', label: 'Date' },
  { key: 'article_nom', label: 'Article' },
  { key: 'type_mouvement_libelle', label: 'Type' },
  { key: 'quantite', label: 'Quantité', align: 'right' },
]

// Le résumé financier vient de l’API agrégée qui lit les soldes et le journal Django.
async function chargerTresorerie() {
  chargementTresorerie.value = true
  erreurTresorerie.value = ''
  try {
    const reponse = await api.get('comptes-tresorerie/resume/')
    resumeTresorerie.value = reponse.data
  } catch (erreur) {
    console.error('Erreur de chargement de la trésorerie :', erreur)
    erreurTresorerie.value = 'Impossible de charger les comptes de trésorerie.'
    resumeTresorerie.value = null
  } finally {
    chargementTresorerie.value = false
  }
}

function compteParType(type) {
  return resumeTresorerie.value?.comptes.find(compte => compte.type_compte === type)
}

// Les listes sont paginées en conservant la compatibilité avec DRF non paginé.
function extraireListe(reponse) {
  if (Array.isArray(reponse.data)) return reponse.data
  if (Array.isArray(reponse.data?.results)) return reponse.data.results
  throw new Error('Format de réponse API inattendu.')
}

// Retourne les composantes de date selon le fuseau métier, quel que soit l’appareil.
function dateMetier(valeur) {
  const date = new Date(valeur)
  if (Number.isNaN(date.getTime())) return null

  const parties = new Intl.DateTimeFormat('en-CA', {
    timeZone: FUSEAU_METIER,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(date)
  const obtenir = type => parties.find(partie => partie.type === type)?.value
  return { annee: Number(obtenir('year')), mois: Number(obtenir('month')), jour: Number(obtenir('day')) }
}

function memeMois(date, annee, mois) {
  const parties = dateMetier(date)
  return parties?.annee === annee && parties?.mois === mois
}

// Charge ventes et achats ensemble pour éviter d’afficher des totaux partiels.
async function chargerActivite() {
  chargementActivite.value = true
  erreurActivite.value = ''
  try {
    const [reponseVentes, reponseAchats] = await Promise.all([
      api.get('ventes/'),
      api.get('achats/'),
    ])
    ventes.value = extraireListe(reponseVentes)
    achats.value = extraireListe(reponseAchats)
  } catch (erreur) {
    console.error('Erreur de chargement de l’activité commerciale :', erreur)
    erreurActivite.value = 'Impossible de charger les ventes et les achats. Vérifiez la connexion puis réessayez.'
    ventes.value = []
    achats.value = []
  } finally {
    chargementActivite.value = false
  }
}

async function chargerArticles() {
  chargementArticles.value = true
  erreurArticles.value = ''
  try {
    articles.value = extraireListe(await api.get('articles/'))
  } catch (erreur) {
    console.error('Erreur de chargement des articles :', erreur)
    erreurArticles.value = 'Impossible de charger les articles.'
    articles.value = []
  } finally {
    chargementArticles.value = false
  }
}

async function chargerMouvements() {
  chargementMouvements.value = true
  erreurMouvements.value = ''
  try {
    mouvements.value = extraireListe(await api.get('mouvements-stock/'))
  } catch (erreur) {
    console.error('Erreur de chargement des mouvements :', erreur)
    erreurMouvements.value = 'Impossible de charger les mouvements de stock.'
    mouvements.value = []
  } finally {
    chargementMouvements.value = false
  }
}

const dateDuJour = computed(() => new Intl.DateTimeFormat('fr-FR', {
  weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: FUSEAU_METIER,
}).format(new Date()))

const aujourdHui = computed(() => dateMetier(new Date()))

// Ces sommes utilisent les montants entiers en FCFA retournés par Django.
// Si les collections grossissent, les agrégats devront venir d’un endpoint résumé côté Django.
const ventesDuJour = computed(() => {
  const cible = aujourdHui.value
  if (!cible) return 0
  return ventes.value.reduce((somme, vente) => {
    const date = dateMetier(vente.date_vente)
    return date?.annee === cible.annee && date?.mois === cible.mois && date?.jour === cible.jour
      ? somme + Number(vente.montant_total || 0) : somme
  }, 0)
})

const ventesDuMois = computed(() => {
  const cible = aujourdHui.value
  return ventes.value.reduce((somme, vente) => somme + (memeMois(vente.date_vente, cible.annee, cible.mois)
    ? Number(vente.montant_total || 0) : 0), 0)
})

const achatsDuMois = computed(() => {
  const cible = aujourdHui.value
  return achats.value.reduce((somme, achat) => somme + (memeMois(achat.date_achat, cible.annee, cible.mois)
    ? Number(achat.montant_total || 0) : 0), 0)
})

// Les champs reste_a_payer sont calculés par les serializers et incluent les paiements déjà enregistrés.
const creancesClients = computed(() => ventes.value.reduce((somme, vente) => somme + Number(vente.reste_a_payer || 0), 0))
const dettesFournisseurs = computed(() => achats.value.reduce((somme, achat) => somme + Number(achat.reste_a_payer || 0), 0))

const articlesEnregistres = computed(() => articles.value.filter(article => article.actif && !article.est_un_service).length)
const articlesDisponibles = computed(() => articles.value.filter(article => article.actif && !article.est_un_service && Number(article.stock_disponible) > 0).length)
const articlesEnRupture = computed(() => articles.value.filter(article => article.actif && !article.est_un_service && Number(article.stock_disponible) <= 0).length)
const articlesEnAlerte = computed(() => articles.value.filter(article => article.actif && !article.est_un_service && Number(article.stock_disponible) > 0 && Number(article.stock_disponible) <= Number(article.stock_minimum)).length)

const valeurTotaleStock = computed(() => articles.value.reduce((total, article) => {
  if (!article.actif || article.est_un_service) return total
  return total + Number(article.stock_disponible || 0) * Number(article.cout_achat_initial || 0)
}, 0))

const nombreEntrees = computed(() => mouvements.value.filter(mouvement => mouvement.type_mouvement === 'ENTREE').length)
const nombreSorties = computed(() => mouvements.value.filter(mouvement => mouvement.type_mouvement === 'SORTIE').length)
const quantiteEntree = computed(() => mouvements.value.filter(mouvement => mouvement.type_mouvement === 'ENTREE').reduce((total, mouvement) => total + Number(mouvement.quantite || 0), 0))
const quantiteSortie = computed(() => mouvements.value.filter(mouvement => mouvement.type_mouvement === 'SORTIE').reduce((total, mouvement) => total + Number(mouvement.quantite || 0), 0))
const derniersMouvements = computed(() => [...mouvements.value].sort((a, b) => new Date(b.date_mouvement) - new Date(a.date_mouvement)).slice(0, 5))

// Un seul passage sur chaque liste alimente les six mois de comparaison.
const comparaisonMensuelle = computed(() => {
  const cible = aujourdHui.value
  const mois = []
  for (let decalage = 5; decalage >= 0; decalage--) {
    const index = cible.annee * 12 + cible.mois - 1 - decalage
    const annee = Math.floor(index / 12)
    const numeroMois = index % 12 + 1
    const date = new Date(Date.UTC(annee, numeroMois - 1, 1))
    mois.push({ annee, mois: numeroMois, nom: new Intl.DateTimeFormat('fr-FR', { month: 'short', year: 'numeric', timeZone: FUSEAU_METIER }).format(date), ventes: 0, achats: 0 })
  }
  const indexMois = new Map(mois.map(item => [`${item.annee}-${item.mois}`, item]))
  for (const vente of ventes.value) {
    const date = dateMetier(vente.date_vente)
    const bucket = date && indexMois.get(`${date.annee}-${date.mois}`)
    if (bucket) bucket.ventes += Number(vente.montant_total || 0)
  }
  for (const achat of achats.value) {
    const date = dateMetier(achat.date_achat)
    const bucket = date && indexMois.get(`${date.annee}-${date.mois}`)
    if (bucket) bucket.achats += Number(achat.montant_total || 0)
  }
  return mois
})

function valeurActivite(montant, chargement, erreur) {
  if (chargement) return 'Chargement…'
  if (erreur) return 'Indisponible'
  return fcfa(montant)
}

function fcfa(montant) {
  return new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'XOF', maximumFractionDigits: 0 }).format(montant)
}

function formaterDateMouvement(date) {
  return new Date(date).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short', timeZone: FUSEAU_METIER })
}

onMounted(() => {
  chargerArticles()
  chargerMouvements()
  chargerActivite()
  chargerTresorerie()
})
</script>

<style scoped>
.dashboard-page { display: grid; min-width: 0; gap: var(--gf-space-6); padding-bottom: var(--gf-space-8); }
.dashboard-section { display: grid; min-width: 0; gap: var(--gf-space-4); }
.dashboard-section--focus { padding: clamp(1rem, 2vw, 1.5rem); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.section-heading { display: flex; min-width: 0; align-items: flex-end; justify-content: space-between; gap: var(--gf-space-4); }
.section-heading h2 { margin: 0; color: var(--gf-color-ink); font-size: clamp(1.15rem, 1.7vw, 1.4rem); letter-spacing: -.02em; }
.section-eyebrow { margin: 0 0 var(--gf-space-1); color: var(--gf-color-brand-700); font-size: var(--gf-text-xs); font-weight: 750; letter-spacing: .09em; text-transform: uppercase; }
.section-description { margin: var(--gf-space-2) 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.dashboard-kpis { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: var(--gf-space-3); }
.dashboard-kpis--cash { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.dashboard-kpis--movement { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.dashboard-link { display: inline-flex; min-height: 2.65rem; flex: 0 0 auto; align-items: center; justify-content: center; padding: .6rem .9rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); background: var(--gf-color-surface); color: var(--gf-color-brand-800); font-size: var(--gf-text-sm); font-weight: 650; text-decoration: none; }
.dashboard-link:hover { border-color: var(--gf-color-brand-700); background: var(--gf-color-brand-100); }
.dashboard-link:focus-visible { outline: 3px solid var(--gf-color-focus); outline-offset: 2px; }
@media (max-width: 70rem) { .dashboard-kpis { grid-template-columns: repeat(3, minmax(0, 1fr)); } .dashboard-kpis--cash { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 48rem) { .dashboard-page { gap: var(--gf-space-5); } .dashboard-section { gap: var(--gf-space-3); } .dashboard-section--focus { padding: var(--gf-space-4); } .dashboard-kpis, .dashboard-kpis--cash, .dashboard-kpis--movement { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--gf-space-3); } .section-heading { align-items: flex-start; flex-direction: column; } }
@media (max-width: 24rem) { .dashboard-kpis, .dashboard-kpis--cash, .dashboard-kpis--movement { grid-template-columns: 1fr; } .dashboard-link { width: 100%; } }
</style>
