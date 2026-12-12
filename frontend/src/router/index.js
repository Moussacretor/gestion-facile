import { createRouter, createWebHistory } from 'vue-router'
import Accueil from '../views/Accueil.vue'
import Articles from '../views/Articles.vue'
import Stocks from '../views/Stocks.vue'
import Alertes from '../views/Alertes.vue'
import Inventaires from '../views/Inventaires.vue'
import Plus from '../views/Plus.vue'
import Ventes from '../views/Ventes.vue'
import Achats from '../views/Achats.vue'


const routes = [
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
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router