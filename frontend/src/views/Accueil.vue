<template>
  <div class="application">
    <header class="entete">
      <div>
        <p class="sous-titre">GESTION COMMERCIALE</p>
        <h1>Tableau de bord</h1>
        <p class="date">{{ dateDuJour }}</p>
      </div>


      <button class="bouton-profil" title="Profil utilisateur">
        G
      </button>
    </header>

    <main class="contenu">
      <section class="banniere">
        <div>
          <strong>Journée d'essai</strong>
          <p>Découvrez les fonctionnalités de votre application.</p>
        </div>
        <span class="badge">Essai</span>
      </section>

      <section class="section">
        <h2>Ma trésorerie</h2>

        <div class="grille tresorerie">
          <article class="carte solde-principal">
            <p>Total trésorerie</p>
            <h3>{{ fcfa(450000) }}</h3>
            <span>Ensemble des comptes</span>
          </article>

          <article class="carte">
            <p>Caisse</p>
            <h3>{{ fcfa(175000) }}</h3>
            <span class="indicateur vert">● Disponible</span>
          </article>

          <article class="carte">
            <p>Banque</p>
            <h3>{{ fcfa(200000) }}</h3>
            <span>Compte bancaire</span>
          </article>

          <article class="carte">
            <p>Mobile Money</p>
            <h3>{{ fcfa(75000) }}</h3>
            <span>Portefeuille mobile</span>
          </article>
        </div>
      </section>

      <section class="section">
        <h2>Activité commerciale</h2>

        <div class="grille indicateurs">
          <article class="carte">
            <p>Ventes du jour</p>
            <h3>{{ fcfa(85000) }}</h3>
            <span>Depuis minuit</span>
          </article>

          <article class="carte">
            <p>Ventes du mois</p>
            <h3>{{ fcfa(1250000) }}</h3>
            <span>Chiffre d'affaires</span>
          </article>

          <article class="carte">
            <p>Achats du mois</p>
            <h3>{{ fcfa(680000) }}</h3>
            <span>Approvisionnements</span>
          </article>

          <article class="carte">
            <p>Valeur du stock</p>
            <h3>{{ fcfa(valeurTotaleStock) }}</h3>
            <span>Valorisation au coût d'achat</span>
          </article>
        </div>
      </section>
      <hr>

      //affichacge reel du stock
      <section class="section">
        <h2>État du stock</h2>

        <div v-if="chargementArticles" class="carte">
          Chargement des statistiques du stock...
        </div>

        <div v-else-if="erreurArticles" class="carte">
          {{ erreurArticles }}
        </div>

        <div v-else class="grille indicateurs">

          <article class="carte">
            <p>Articles enregistrés</p>
            <h3>{{ articlesEnregistres }}</h3>
            <span>Total des articles actifs</span>
          </article>

          <article class="carte">
            <p>Articles disponibles</p>
            <h3 class="indicateur-positif">
              {{ articlesDisponibles }}
            </h3>
            <span>Stock supérieur à zéro</span>
          </article>

          <article class="carte">
            <p>Articles en rupture</p>
            <h3 class="montant-rouge">
              {{ articlesEnRupture }}
            </h3>
            <span>Stock égal à zéro</span>
          </article>

          <article class="carte">
            <p>Articles en alerte</p>
            <h3 class="montant-orange">
              {{ articlesEnAlerte }}
            </h3>
            <span>Sous le seuil minimum</span>
          </article>

          <article class="carte">
            <p>Valeur totale du stock</p>
            <h3>{{ fcfa(valeurTotaleStock) }}</h3>
            <span>Valorisation au coût d'achat</span>
          </article>

        </div>
      </section>
      <hr>
      <section class="section">
        <h2>Mouvements de stock</h2>

        <div class="grille indicateurs">
          <article class="carte">
            <p>Nombre d'entrées</p>
            <h3 class="indicateur-positif">{{ nombreEntrees }}</h3>
            <span>Opérations enregistrées</span>
          </article>

          <article class="carte">
            <p>Nombre de sorties</p>
            <h3 class="montant-rouge">{{ nombreSorties }}</h3>
            <span>Opérations enregistrées</span>
          </article>

          <article class="carte">
            <p>Quantité totale entrée</p>
            <h3>{{ quantiteEntree }}</h3>
            <span>Unités enregistrées</span>
          </article>

          <article class="carte">
            <p>Quantité totale sortie</p>
            <h3>{{ quantiteSortie }}</h3>
            <span>Unités enregistrées</span>
          </article>
        </div>

        <article class="carte historique-accueil">
          <div class="entete-carte">
            <div>
              <h3>Derniers mouvements</h3>
              <p>Les cinq opérations les plus récentes</p>
            </div>
          </div>

          <div v-if="chargementMouvements" class="etat-accueil">
            Chargement des mouvements...
          </div>

          <div v-else-if="derniersMouvements.length === 0" class="etat-accueil">
            Aucun mouvement enregistré.
          </div>

          <div v-else class="tableau-accueil">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Article</th>
                  <th>Type</th>
                  <th>Quantité</th>
                </tr>
              </thead>

              <tbody>
                <tr v-for="mouvement in derniersMouvements" :key="mouvement.id">
                  <td>{{ formaterDateMouvement(mouvement.date_mouvement) }}</td>
                  <td>{{ mouvement.article_nom }}</td>
                  <td>
                    <span class="badge-mouvement" :class="mouvement.type_mouvement === 'ENTREE'
                      ? 'mouvement-entree'
                      : 'mouvement-sortie'">
                      {{ mouvement.type_mouvement_libelle }}
                    </span>
                  </td>
                  <td>{{ mouvement.quantite }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </article>
      </section>

      <hr>
      <section class="section">
        <h2>Créances et dettes</h2>

        <div class="grille deux-colonnes">
          <article class="carte">
            <p>À recevoir des clients</p>
            <h3 class="montant-orange">{{ fcfa(185000) }}</h3>
            <span>Créances clients</span>
          </article>

          <article class="carte">
            <p>À payer aux fournisseurs</p>
            <h3 class="montant-rouge">{{ fcfa(125000) }}</h3>
            <span>Dettes fournisseurs</span>
          </article>
        </div>
      </section>

      <section class="section">
        <GraphiqueVentes :ventes="ventes" />
      </section>

      <section class="section">
        <GraphiqueComparaison :donnees="comparaisonMensuelle" />
      </section>

    </main>

    <Navigation />

    <div v-if="notification" class="notification" role="status">
      {{ notification }}
    </div>


  </div>
</template>

<script setup>

import GraphiqueComparaison from '../components/graphiques/GraphiqueComparaison.vue'
import GraphiqueVentes from '../components/graphiques/GraphiqueVentes.vue'

// Recuperer les article depuis django
import { computed, ref, onMounted } from 'vue'
import Navigation from '../components/Navigation.vue'
import api from '../services/api'

const notification = ref('')

const articles = ref([])

// Ventes récupérées depuis Django
const ventes = ref([])
const chargementVentes = ref(false)
const erreurVentes = ref('')

// achat depuis django
const achats = ref([])
const chargementAchats = ref(false)
const erreurAchats = ref('')

const mouvements = ref([])
const chargementMouvements = ref(false)

const chargementArticles = ref(false)
const erreurArticles = ref('')

// Charger les articles depuis Django
async function chargerArticles() {
  chargementArticles.value = true
  erreurArticles.value = ''

  try {
    const reponse = await api.get('articles/')

    articles.value = Array.isArray(reponse.data)
      ? reponse.data
      : reponse.data.results || []

  } catch (erreur) {
    console.error('Erreur de chargement des articles :', erreur)
    erreurArticles.value = 'Impossible de charger les articles.'
  } finally {
    chargementArticles.value = false
  }
}

// Charger les ventes depuis Django
async function chargerVentes() {
  chargementVentes.value = true
  erreurVentes.value = ''

  try {
    const reponse = await api.get('ventes/')

    ventes.value = Array.isArray(reponse.data)
      ? reponse.data
      : reponse.data.results || []

  } catch (erreur) {
    console.error('Erreur de chargement des ventes :', erreur)
    erreurVentes.value = 'Impossible de charger les ventes.'
  } finally {
    chargementVentes.value = false
  }
}

// Charger les achats depuis Django
async function chargerAchats() {
  chargementAchats.value = true
  erreurAchats.value = ''

  try {
    const reponse = await api.get('achats/')

    achats.value = Array.isArray(reponse.data)
      ? reponse.data
      : reponse.data.results || []

  } catch (erreur) {
    console.error('Erreur de chargement des achats :', erreur)
    erreurAchats.value = 'Impossible de charger les achats.'
  } finally {
    chargementAchats.value = false
  }
}

async function chargerMouvements() {
  chargementMouvements.value = true

  try {
    const reponse = await api.get('mouvements-stock/')

    mouvements.value = Array.isArray(reponse.data)
      ? reponse.data
      : reponse.data.results || []

  } catch (erreur) {
    console.error('Erreur de chargement des mouvements :', erreur)
  } finally {
    chargementMouvements.value = false
  }
}

// Nombre total de mouvements
const nombreEntrees = computed(() =>
  mouvements.value.filter(m => m.type_mouvement === 'ENTREE').length
)

const nombreSorties = computed(() =>
  mouvements.value.filter(m => m.type_mouvement === 'SORTIE').length
)

// Quantités totales
const quantiteEntree = computed(() =>
  mouvements.value
    .filter(m => m.type_mouvement === 'ENTREE')
    .reduce((total, m) => total + Number(m.quantite || 0), 0)
)

const quantiteSortie = computed(() =>
  mouvements.value
    .filter(m => m.type_mouvement === 'SORTIE')
    .reduce((total, m) => total + Number(m.quantite || 0), 0)
)

// Cinq derniers mouvements
const derniersMouvements = computed(() =>
  [...mouvements.value]
    .sort(
      (a, b) =>
        new Date(b.date_mouvement) - new Date(a.date_mouvement)
    )
    .slice(0, 5)
)

// Statistiques du stock
const articlesEnregistres = computed(() =>
  articles.value.filter(article => article.actif && !article.est_un_service).length
)

const articlesDisponibles = computed(() =>
  articles.value.filter(
    article => article.actif && !article.est_un_service && article.stock_disponible > 0
  ).length
)

const articlesEnRupture = computed(() =>
  articles.value.filter(
    article => article.actif && !article.est_un_service && article.stock_disponible <= 0
  ).length
)

const articlesEnAlerte = computed(() =>
  articles.value.filter(
    article =>
      article.actif &&
      !article.est_un_service &&
      article.stock_disponible > 0 &&
      article.stock_disponible <= article.stock_minimum
  ).length
)

const valeurTotaleStock = computed(() =>
  articles.value.reduce((total, article) => {
    if (!article.actif || article.est_un_service) {
      return total
    }

    const quantite = Number(article.stock_disponible || 0)
    const cout = Number(article.cout_achat_initial || 0)

    return total + quantite * cout
  }, 0)
)

// Formater la date des mouvements
function formaterDateMouvement(date) {
  return new Date(date).toLocaleString('fr-FR', {
    dateStyle: 'short',
    timeStyle: 'short',
  })
}

onMounted(() => {
  chargerArticles()
  chargerMouvements()
  chargerVentes()
  chargerAchats()
})


// Préparer les données mensuelles des ventes et achats
const comparaisonMensuelle = computed(() => {
  const resultat = []
  const aujourdHui = new Date()

  for (let i = 5; i >= 0; i--) {
    const date = new Date(
      aujourdHui.getFullYear(),
      aujourdHui.getMonth() - i,
      1
    )

    resultat.push({
      annee: date.getFullYear(),
      mois: date.getMonth(),
      nom: date.toLocaleDateString('fr-FR', {
        month: 'short',
        year: 'numeric'
      }),
      ventes: 0,
      achats: 0
    })
  }

  ventes.value.forEach(vente => {
    const date = new Date(vente.date_vente)

    const mois = resultat.find(
      item =>
        item.annee === date.getFullYear() &&
        item.mois === date.getMonth()
    )

    if (mois) {
      mois.ventes += Number(vente.montant_total) || 0
    }
  })

  achats.value.forEach(achat => {
    const date = new Date(achat.date_achat)

    const mois = resultat.find(
      item =>
        item.annee === date.getFullYear() &&
        item.mois === date.getMonth()
    )

    if (mois) {
      mois.achats += Number(achat.montant_total) || 0
    }
  })

  return resultat
})

const dateDuJour = computed(() => {
  return new Intl.DateTimeFormat('fr-FR', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(new Date())
})

function fcfa(montant) {
  return new Intl.NumberFormat('fr-FR', {
    style: 'currency',
    currency: 'XOF',
    maximumFractionDigits: 0,
  }).format(montant)
}

function messageGraphique() {
  notification.value = 'Les statistiques seront connectées à Django prochainement.'

  setTimeout(() => {
    notification.value = ''
  }, 3000)
}
</script>

<style>
.historique-accueil {
  margin-top: 16px;
  overflow: hidden;
}

.tableau-accueil {
  width: 100%;
  overflow-x: auto;
  margin-top: 15px;
}

.tableau-accueil table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  font-size: 13px;
}

.tableau-accueil th,
.tableau-accueil td {
  padding: 13px 10px;
  border-bottom: 1px solid #e8edf3;
  white-space: nowrap;
}

.tableau-accueil th {
  color: #64748b;
  font-weight: 600;
}

.badge-mouvement {
  display: inline-block;
  padding: 5px 9px;
  border-radius: 20px;
  font-size: 11px;
  font-weight: bold;
}

.mouvement-entree {
  background: #dcfce7;
  color: #166534;
}

.mouvement-sortie {
  background: #fee2e2;
  color: #991b1b;
}

.etat-accueil {
  padding: 25px 10px;
  color: #64748b;
  text-align: center;
  font-size: 13px;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: Arial, Helvetica, sans-serif;
  background: #f5f7fb;
  color: #172033;
}

button {
  font: inherit;
  cursor: pointer;
}

.indicateur-positif {
  color: #15803d;
}

hr {

  width: 100%;
  height: 15px;
}

.application {
  min-height: 100vh;
  padding-bottom: 90px;
}

.entete {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
  padding: 28px 5%;
  background: white;
  border-bottom: 1px solid #e8edf3;
}

.sous-titre {
  margin: 0 0 8px;
  color: #15803d;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 1.5px;
}

.entete h1 {
  margin: 0;
  font-size: 26px;
}

.date {
  margin: 8px 0 0;
  color: #64748b;
  font-size: 13px;
  text-transform: capitalize;
}

.bouton-profil {
  width: 44px;
  height: 44px;
  border: 0;
  border-radius: 50%;
  background: #15803d;
  color: white;
  font-size: 18px;
  font-weight: bold;
}

.contenu {
  width: min(1200px, 100%);
  margin: auto;
  padding: 24px 5%;
}

.banniere {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 30px;
  padding: 18px;
  background: #ecfdf5;
  border: 1px solid #bbf7d0;
  border-radius: 12px;
  color: #166534;
}

.banniere p {
  margin: 7px 0 0;
  font-size: 13px;
  line-height: 1.5;
}

.badge,
.etiquette {
  padding: 7px 10px;
  border-radius: 20px;
  background: white;
  color: #15803d;
  font-size: 11px;
  font-weight: bold;
  white-space: nowrap;
}

.section {
  margin-bottom: 32px;
}

.section>h2 {
  margin: 0 0 16px;
  font-size: 19px;
}

.grille {
  display: grid;
  gap: 14px;
}

.tresorerie,
.indicateurs {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.deux-colonnes {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.carte {
  min-width: 0;
  padding: 20px;
  background: white;
  border: 1px solid #e8edf3;
  border-radius: 14px;
  box-shadow: 0 3px 12px rgba(15, 23, 42, 0.025);
}

.carte>p {
  margin: 0 0 12px;
  color: #64748b;
  font-size: 13px;
}

.carte h3 {
  margin: 0 0 10px;
  font-size: clamp(16px, 2.5vw, 23px);
  overflow-wrap: anywhere;
}

.carte>span {
  color: #94a3b8;
  font-size: 11px;
}

.solde-principal {
  grid-column: 1 / -1;
  background: #166534;
  color: white;
}

.solde-principal>p,
.solde-principal>span {
  color: #dcfce7;
}

.solde-principal h3 {
  font-size: 30px;
}

.indicateur.vert {
  color: #15803d;
}

.montant-orange {
  color: #c2410c;
}

.montant-rouge {
  color: #dc2626;
}

.graphique {
  padding: 22px;
}

.entete-carte {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
}

.entete-carte h3 {
  font-size: 16px;
}

.entete-carte p {
  color: #64748b;
  font-size: 12px;
}

.graphique-vide {
  min-height: 150px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 15px;
  color: #94a3b8;
  text-align: center;
}

.graphique-icone {
  font-size: 35px;
}

.graphique-vide p {
  max-width: 300px;
  font-size: 12px;
  line-height: 1.6;
}

.bouton-secondaire {
  width: 100%;
  padding: 12px;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
  background: #f0fdf4;
  color: #166534;
  font-weight: 600;
}

.notification {
  position: fixed;
  right: 16px;
  bottom: 90px;
  left: 16px;
  z-index: 200;
  padding: 15px;
  border-radius: 10px;
  background: #172033;
  color: white;
  font-size: 13px;
  text-align: center;
}

@media (min-width: 768px) {
  .application {
    padding-top: 75px;
    padding-bottom: 30px;
  }

  .tresorerie,
  .indicateurs {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .solde-principal {
    grid-column: auto;
  }

  .notification {
    right: 25px;
    bottom: 25px;
    left: auto;
    max-width: 400px;
  }
}

@media (max-width: 380px) {
  .carte {
    padding: 14px;
  }

  .entete h1 {
    font-size: 22px;
  }
}
</style>
