
<template>
  <main class="page-stocks">
    <header class="entete">
      <div>
        <p class="surtitre">GESTION COMMERCIALE</p>
        <h1>Gestion des stocks</h1>
        <p class="description">
          Suis les quantités disponibles et les mouvements de marchandises.
        </p>
      </div>

      <button class="bouton-principal" @click="ouvrirFormulaire()">
        + Nouveau mouvement
      </button>
    </header>

    <div v-if="message" class="message" :class="typeMessage">
      {{ message }}
    </div>

    <section class="statistiques">
      <article class="carte-stat">
        <span>Articles suivis</span>
        <strong>{{ stocks.length }}</strong>
      </article>

      <article class="carte-stat">
        <span>Stocks faibles</span>
        <strong class="texte-orange">{{ stocksFaibles }}</strong>
      </article>

      <article class="carte-stat">
        <span>Ruptures de stock</span>
        <strong class="texte-rouge">{{ ruptures }}</strong>
      </article>

      <article class="carte-stat">
        <span>Total des entrées</span>
        <strong class="texte-vert">{{ formaterNombre(totalEntrees) }}</strong>
      </article>

      <article class="carte-stat">
        <span>Total des sorties</span>
        <strong class="texte-rouge">{{ formaterNombre(totalSorties) }}</strong>
      </article>

      <article class="carte-stat">
        <span>Nombre de mouvements</span>
        <strong>{{ nombreMouvements }}</strong>
      </article>
    </section>

    <section class="contenu">
      <div class="barre-outils">
        <input
          v-model="recherche"
          type="search"
          class="champ-recherche"
          placeholder="Rechercher un article par nom ou référence..."
        />

        <button class="bouton-secondaire" @click="chargerDonnees">
          Actualiser
        </button>
      </div>

      <div v-if="chargement" class="etat">
        Chargement des données...
      </div>

      <div v-else-if="erreur" class="etat erreur">
        {{ erreur }}
        <button @click="chargerDonnees">Réessayer</button>
      </div>

      <div v-else-if="stocksFiltres.length === 0" class="etat">
        Aucun article trouvé.
        Commence par ajouter des articles dans le catalogue.
      </div>

      <div v-else class="tableau-conteneur">
        <table>
          <thead>
            <tr>
              <th>Référence</th>
              <th>Article</th>
              <th>Unité</th>
              <th>Stock disponible</th>
              <th>Stock minimum</th>
              <th>État</th>
              <th>Action</th>
            </tr>
          </thead>

          <tbody>
            <tr v-for="article in stocksFiltres" :key="article.id">
              <td class="reference">{{ article.reference }}</td>
              <td class="nom">{{ article.nom }}</td>
              <td>{{ article.unite }}</td>

              <td class="quantite">
                {{ formaterNombre(article.stock_disponible) }}
              </td>

              <td>{{ formaterNombre(article.stock_minimum) }}</td>

              <td>
                <span class="badge" :class="classeEtat(article)">
                  {{ libelleEtat(article) }}
                </span>
              </td>

              <td>
                <button
                  class="bouton-action"
                  @click="ouvrirFormulaire(article)"
                >
                  Mouvement
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="contenu historique">
      <div class="titre-section">
        <div>
          <h2>Historique des mouvements</h2>
          <p>Les entrées et sorties enregistrées dans Django.</p>
        </div>
      </div>

      <div class="filtres-historique">
        <input
          v-model="rechercheMouvement"
          type="search"
          placeholder="Rechercher un article..."
        />

        <select v-model="filtreTypeMouvement">
          <option value="TOUS">Tous les mouvements</option>
          <option value="ENTREE">Entrées uniquement</option>
          <option value="SORTIE">Sorties uniquement</option>
          <option value="CORRECTION">Corrections d'inventaire</option>
        </select>

        <label>
          Du :
          <input type="date" v-model="dateDebut" />
        </label>

        <label>
          Au :
          <input type="date" v-model="dateFin" />
        </label>
      </div>

      <div v-if="chargementMouvements" class="etat">
        Chargement de l'historique...
      </div>

      <div v-else-if="mouvementsFiltres.length === 0" class="etat">
        Aucun mouvement ne correspond à votre recherche ou à vos filtres.
      </div>

      <div v-else class="tableau-conteneur">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Référence</th>
              <th>Article</th>
              <th>Type</th>
              <th>Quantité</th>
              <th>Motif</th>
            </tr>
          </thead>

          <tbody>
            <tr v-for="mouvement in mouvementsFiltres" :key="mouvement.id">
              <td>{{ formaterDate(mouvement.date_mouvement) }}</td>
              <td>{{ mouvement.article_reference }}</td>
              <td>{{ mouvement.article_nom }}</td>

              <td>
                <span
                  class="badge"
                  :class="
                    mouvement.type_mouvement === 'ENTREE'
                      ? 'badge-entree'
                      : 'badge-sortie'
                  "
                >
                  {{
                    (mouvement.motif || '').toLowerCase().startsWith('correction inventaire')
                      ? (mouvement.type_mouvement === 'ENTREE'
                          ? 'Correction positive'
                          : 'Correction négative')
                      : mouvement.type_mouvement_libelle
                  }}
                </span>
              </td>

              <td class="quantite">
                {{ formaterNombre(mouvement.quantite) }}
              </td>

              <td>{{ mouvement.motif || '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Formulaire de mouvement -->
    <div
      v-if="formulaireOuvert"
      class="fond-modal"
      @click.self="fermerFormulaire"
    >
      <section class="modal">
        <div class="entete-modal">
          <div>
            <p class="surtitre">GESTION DU STOCK</p>
            <h2>Nouveau mouvement</h2>
          </div>

          <button class="fermer" @click="fermerFormulaire">×</button>
        </div>

        <form @submit.prevent="enregistrerMouvement">
          <label>
            Article *
            <select v-model="formulaire.article" required>
              <option value="" disabled>Choisir un article</option>

              <option
                v-for="article in articlesPhysiques"
                :key="article.id"
                :value="String(article.id)"
              >
                {{ article.reference }} — {{ article.nom }}
                (stock : {{ formaterNombre(article.stock_disponible) }})
              </option>
            </select>
          </label>

          <label>
            Type de mouvement *
            <select v-model="formulaire.type_mouvement" required>
              <option value="ENTREE">Entrée de stock</option>
              <option value="SORTIE">Sortie de stock</option>
            </select>
          </label>

          <label>
            Quantité *
            <input
              v-model="formulaire.quantite"
              type="number"
              min="1" 
              step="1"
              required
            />
          </label>

          <label>
            Motif
            <input
              v-model.trim="formulaire.motif"
              type="text"
              maxlength="200"
              placeholder="Ex. : livraison, vente, perte..."
            />
          </label>

          <p v-if="articleSelectionne" class="info-stock">
            Stock actuel :
            <strong>
              {{ formaterNombre(articleSelectionne.stock_disponible) }}
              {{ articleSelectionne.unite }}
            </strong>
          </p>

          <p v-if="erreurFormulaire" class="erreur-formulaire">
            {{ erreurFormulaire }}
          </p>

          <div class="actions-formulaire">
            <button
              type="button"
              class="bouton-secondaire"
              @click="fermerFormulaire"
            >
              Annuler
            </button>

            <button
              type="submit"
              class="bouton-principal"
              :disabled="enregistrement"
            >
              {{ enregistrement ? 'Enregistrement...' : 'Enregistrer' }}
            </button>
          </div>
        </form>
      </section>
    </div>
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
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

function classeEtat(article) {
  const stock = Number(article.stock_disponible)
  const minimum = Number(article.stock_minimum)

  if (!article.actif) return 'badge-inactif'
  if (stock <= 0) return 'badge-rupture'
  if (stock <= minimum) return 'badge-faible'

  return 'badge-normal'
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
* {
  box-sizing: border-box;
}

.page-stocks {
  min-height: 100vh;
  padding: 30px;
  background: #f5f7fb;
  color: #172033;
  font-family: Arial, sans-serif;
}

.entete {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  margin-bottom: 28px;margin-top: 50px;
}

.surtitre {
  color: #64748b;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 1.5px;
  margin: 0 0 8px;
}

h1 {
  margin: 0;
  font-size: 30px;
}

.description {
  margin-top: 8px;
  color: #64748b;
  font-size: 14px;
}

.bouton-principal,
.bouton-secondaire,
.bouton-action {
  border: none;
  border-radius: 9px;
  padding: 11px 15px;
  cursor: pointer;
  font-weight: 700;
  font-size: 13px;
}

.bouton-principal {
  color: white;
  background: #2563eb;
}

.bouton-principal:hover {
  background: #1d4ed8;
}

.bouton-principal:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.bouton-secondaire {
  color: #334155;
  background: white;
  border: 1px solid #dbe2ea;
}

.statistiques {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
  margin-bottom: 24px;
}

.carte-stat,
.contenu {
  background: white;
  border: 1px solid #e7ebf2;
  border-radius: 14px;
}

.carte-stat {
  padding: 22px;
}

.carte-stat span {
  display: block;
  color: #64748b;
  font-size: 13px;
  margin-bottom: 12px;
}

.carte-stat strong {
  font-size: 28px;
}

.texte-orange {
  color: #d97706;
}

.texte-rouge {
  color: #dc2626;
}

.texte-vert {
  color: #16a34a;
}

.contenu {
  padding: 22px;
  margin-bottom: 24px;
}

.barre-outils {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.champ-recherche {
  flex: 1;
  min-width: 0;
  padding: 12px 14px;
  border: 1px solid #dbe2ea;
  border-radius: 9px;
  font-size: 14px;
}

.titre-section {
  margin-bottom: 20px;
}

.titre-section h2 {
  margin: 0;
  font-size: 20px;
}

.titre-section p {
  margin: 7px 0 0;
  color: #64748b;
  font-size: 13px;
}

.tableau-conteneur {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  white-space: nowrap;
  font-size: 13px;
}

th {
  background: #f8fafc;
  color: #64748b;
  text-align: left;
  font-weight: 700;
}

th,
td {
  padding: 15px 12px;
  border-bottom: 1px solid #edf0f5;
}

.reference {
  color: #2563eb;
  font-weight: 700;
}

.nom,
.quantite {
  font-weight: 700;
}

.badge {
  display: inline-block;
  border-radius: 20px;
  padding: 5px 9px;
  font-size: 11px;
  font-weight: 700;
}

.badge-entree,
.badge-normal {
  color: #166534;
  background: #dcfce7;
}

.badge-sortie,
.badge-rupture {
  color: #991b1b;
  background: #fee2e2;
}

.badge-faible {
  color: #92400e;
  background: #fef3c7;
}

.badge-inactif {
  color: #475569;
  background: #e2e8f0;
}

.bouton-action {
  padding: 8px 10px;
  color: #1d4ed8;
  background: #eff6ff;
}

.etat {
  padding: 35px 15px;
  color: #64748b;
  text-align: center;
}

.etat button {
  display: block;
  margin: 12px auto 0;
  padding: 8px 12px;
  cursor: pointer;
}

.erreur,
.erreur-formulaire {
  color: #b91c1c;
}

.message {
  padding: 13px 16px;
  margin-bottom: 20px;
  border-radius: 9px;
  font-size: 14px;
}

.succes {
  color: #166534;
  background: #dcfce7;
}

.message.erreur {
  color: #991b1b;
  background: #fee2e2;
}

.fond-modal {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgb(15 23 42 / 55%);
  overflow-y: auto;
}

.modal {
  width: min(100%, 520px);
  max-height: 90vh;
  overflow-y: auto;
  padding: 26px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgb(0 0 0 / 20%);
}

.entete-modal {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 25px;
}

.entete-modal h2 {
  margin: 0;
  font-size: 23px;
}

.fermer {
  width: 35px;
  height: 35px;
  border: none;
  border-radius: 8px;
  background: #f1f5f9;
  font-size: 24px;
  cursor: pointer;
}

form label {
  display: block;
  margin-bottom: 17px;
  color: #334155;
  font-size: 13px;
  font-weight: 700;
}

form input,
form select {
  display: block;
  width: 100%;
  margin-top: 8px;
  padding: 12px;
  border: 1px solid #dbe2ea;
  border-radius: 8px;
  font-size: 14px;
  background: white;
}

.info-stock {
  padding: 12px;
  border-radius: 8px;
  background: #f1f5f9;
  color: #475569;
  font-size: 13px;
}

.erreur-formulaire {
  font-size: 13px;
  line-height: 1.5;
}

.actions-formulaire {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 25px;
}

/*pour les erecherche dans l'historique */
.filtres-historique {
  display: grid;
  grid-template-columns: 2fr 1.5fr 1fr 1fr;
  gap: 12px;
  margin-bottom: 20px;
}

.filtres-historique input,
.filtres-historique select {
  width: 100%;
  min-width: 0;
  padding: 11px;
  border: 1px solid #dbe2ea;
  border-radius: 8px;
  background: white;
  font-size: 13px;
}

.filtres-historique label {
  color: #64748b;
  font-size: 12px;
}

@media (max-width: 700px) {
  .filtres-historique {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 700px) {
  .page-stocks {
    padding: 18px 12px 90px;
  }

  .entete {
    align-items: flex-start;
    flex-direction: column;
  }

  h1 {
    font-size: 25px;
  }

  .statistiques {
    gap: 9px;
  }

  .carte-stat {
    padding: 14px 10px;
  }

  .carte-stat span {
    font-size: 11px;
  }

  .carte-stat strong {
    font-size: 22px;
  }

  .contenu {
    padding: 12px;
  }

  .barre-outils {
    flex-direction: column;
  }

  .modal {
    padding: 19px;
  }
}
</style>

