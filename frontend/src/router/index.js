import { createRouter, createWebHistory } from 'vue-router'
import Accueil from '../views/Accueil.vue'
import Articles from '../views/Articles.vue'
import Stocks from '../views/Stocks.vue'
import Alertes from '../views/Alertes.vue'
import Inventaires from '../views/Inventaires.vue'
import Plus from '../views/Plus.vue'
import Ventes from '../views/Ventes.vue'
import Achats from '../views/Achats.vue'
import Tresorerie from '../views/Tresorerie.vue'
import Connexion from '../views/Connexion.vue'
import { useAuthStore } from '../stores/auth'
import Entreprises from '../views/Entreprises.vue'
import Membres from '../views/Membres.vue'
import PlateformeEntreprises from '../views/PlateformeEntreprises.vue'
import Clients from '../views/Clients.vue'
import Fournisseurs from '../views/Fournisseurs.vue'


const routes = [
  {
    path: '/connexion',
    name: 'connexion',
    component: Connexion,
    meta: { public: true },
  },
  { path: '/entreprises', name: 'entreprises', component: Entreprises },
  { path: '/membres', name: 'membres', component: Membres, meta: { administrateurEntreprise: true } },
  { path: '/clients', name: 'clients', component: Clients, meta: { rolesEntreprise: ['ADMINISTRATEUR', 'GERANT', 'VENDEUR'] } },
  { path: '/fournisseurs', name: 'fournisseurs', component: Fournisseurs, meta: { rolesEntreprise: ['ADMINISTRATEUR', 'GERANT'] } },
  { path: '/plateforme', name: 'plateforme', redirect: { name: 'plateforme-entreprises' } },
  { path: '/plateforme/entreprises', name: 'plateforme-entreprises', component: PlateformeEntreprises, meta: { plateforme: true } },
  {
  path: '/stocks',
  name: 'stocks',
  component: Stocks,
  },

  {
  path: '/inventaires',
  name: 'inventaires',
  component: Inventaires,
  },

  {
  path: '/alertes',
  name: 'alertes',
  component: Alertes,
  },

  {
    path: '/',
    name: 'accueil',
    component: Accueil,
  },
  {
    path: '/ventes',
    name: 'ventes',
    component: Ventes,
  },
  {
    path: '/achats',
    name: 'achats',
    component: Achats,
  },
  {
    path: '/articles', name: 'articles', component: Articles },
  
  {
  path: '/plus',
  name: 'plus',
  component: Plus,
  },
  {
    path: '/tresorerie',
    name: 'tresorerie',
    component: Tresorerie,
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Le tenant métier provient de la session Django, après vérification de l'appartenance.
router.beforeEach(async to => {
  const auth = useAuthStore()
  try {
    await auth.initialiser()
  } catch {
    return to.name === 'connexion' ? true : { name: 'connexion' }
  }

  if (to.meta.plateforme) {
    if (!auth.estConnecte) return { name: 'connexion' }
    return auth.estSuperadministrateurPlateforme ? true : { name: 'accueil' }
  }

  if (to.meta.public) {
    if (auth.estConnecte && auth.estSuperadministrateurPlateforme) return { name: 'plateforme' }
    return auth.estConnecte && auth.entrepriseActive ? { name: 'accueil' } : true
  }

  if (!auth.estConnecte || !auth.entrepriseActive) return { name: 'connexion' }
  if (to.meta.administrateurEntreprise && auth.roleActif !== 'ADMINISTRATEUR') return { name: 'accueil' }
  if (to.meta.rolesEntreprise && !to.meta.rolesEntreprise.includes(auth.roleActif)) return { name: 'accueil' }
  return true
})

export default router
