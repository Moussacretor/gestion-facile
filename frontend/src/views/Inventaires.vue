<template>
  <div class="inventaires-page">
    <div class="page-header">
      <div>
        <h1>Inventaires</h1>
        <p>Effectuez et suivez vos inventaires de stock.</p>
      </div>

      <button @click="afficherFormulaire = !afficherFormulaire">
        + Nouvel inventaire
      </button>
    </div>

    <!-- Formulaire de création -->
    <div v-if="afficherFormulaire" class="formulaire">
      <h2>Créer un inventaire</h2>

      <form @submit.prevent="creerInventaire">
        <label for="nom">Nom de l'inventaire</label>

        <input
          id="nom"
          v-model="nouveauNom"
          type="text"
          placeholder="Ex : Inventaire général novembre 2026"
          required
        >

        <div class="form-actions">
          <button type="button" @click="afficherFormulaire = false">
            Annuler
          </button>

          <button type="submit" :disabled="chargementCreation">
            {{ chargementCreation ? 'Création...' : 'Créer l’inventaire' }}
          </button>
        </div>
      </form>
    </div>

    <!-- Messages -->
    <p v-if="chargement" class="message">Chargement des inventaires...</p>
    <p v-if="erreur" class="erreur">{{ erreur }}</p>
    <p v-if="message" class="succes">{{ message }}</p>

    <!-- Détail de l'inventaire sélectionné -->
    <div v-if="inventaireSelectionne" class="detail-inventaire">

    <div class="detail-header">
        <div>
        <h2>{{ inventaireSelectionne.nom }}</h2>
        <p>Comptage physique des articles</p>
        </div>

        <button @click="inventaireSelectionne = null">
        Retour à la liste
        </button>

    </div>

    <div
        v-if="inventaireSelectionne.statut !== 'VALIDE'"
        class="validation-section"
    >
        <div>
            <strong>Validation de l'inventaire</strong>
            <p>Les écarts constatés seront appliqués aux stocks.</p>
        </div>

        <button
            class="btn-valider"
            :disabled="chargementValidation"
            @click="validerInventaire"
        >
            {{ chargementValidation ? 'Validation...' : 'Valider l’inventaire' }}
        </button>
    </div>

    <div v-else class="inventaire-valide">
        ✓ Cet inventaire a déjà été validé.
    </div>


    <p v-if="chargementDetail">
        Chargement des articles...
    </p>

    <div v-else class="table-container">
        <table>
        <thead>
            <tr>
            <th>Référence</th>
            <th>Article</th>
            <th>Stock théorique</th>
            <th>Quantité comptée</th>
            <th>Écart</th>
            </tr>
        </thead>

        <tbody>
            <tr v-for="ligne in lignesInventaire" :key="ligne.id">
            <td>{{ ligne.article_reference }}</td>
            <td>{{ ligne.article_nom }}</td>
            <td>{{ ligne.stock_theorique }}</td>
            <td>
                <input
                    v-model.number="ligne.quantite_comptee"
                    type="number"
                    min="0"
                    step="1"
                    placeholder="Quantité"
                    :disabled="inventaireSelectionne.statut === 'VALIDE'"
                >

                <button
                    v-if="inventaireSelectionne.statut !== 'VALIDE'"
                    class="btn-enregistrer"
                    @click="enregistrerComptage(ligne)"
                >
                    Enregistrer
                </button>
            </td>
            <td>
                <span
                    v-if="ligne.quantite_comptee !== null"
                    :class="{
                    'ecart-positif': ligne.ecart > 0,
                    'ecart-negatif': ligne.ecart < 0,
                    'ecart-nul': ligne.ecart === 0
                    }"
                >
                    {{ ligne.ecart > 0 ? '+' : '' }}{{ ligne.ecart }}
                </span>

                <span v-else>-</span>
            </td>
            </tr>
        </tbody>
        </table>
    </div>

    </div>

    <!-- Statistiques des inventaires -->
    <div v-if="!inventaireSelectionne" class="statistiques-inventaires">

    <div class="stat-card">
        <div class="stat-icon">📋</div>
        <div>
        <p>Total inventaires</p>
        <h2>{{ totalInventaires }}</h2>
        </div>
    </div>

    <div class="stat-card">
        <div class="stat-icon">⏳</div>
        <div>
        <p>En cours</p>
        <h2>{{ inventairesEnCours }}</h2>
        </div>
    </div>

    <div class="stat-card">
        <div class="stat-icon">✅</div>
        <div>
        <p>Inventaires validés</p>
        <h2>{{ inventairesValides }}</h2>
        </div>
    </div>

    </div>

    <!-- Liste des inventaires -->
    <div v-if="!inventaireSelectionne" class="recherche-inventaire">
        <input
            v-model="recherche"
            type="text"
            placeholder="Rechercher un inventaire..."
        >
    </div>
    <div class="table-container" v-if="!chargement">
      <table v-if="inventairesFiltres.length > 0">
        <thead>
          <tr>
            <th>Nom</th>
            <th>Date de création</th>
            <th>Articles</th>
            <th>Statut</th>
            <th>Action</th>
          </tr>
        </thead>

        <tbody>
            <tr v-for="inventaire in inventairesFiltres" :key="inventaire.id">              <td>{{ inventaire.nom }}</td>
            <td>{{ formaterDate(inventaire.date_creation) }}</td>
            <td>{{ inventaire.nombre_articles }}</td>
            <td>
              <span
                :class="inventaire.statut === 'VALIDE' ? 'badge-valide' : 'badge-brouillon'"
              >
                {{ inventaire.statut === 'VALIDE' ? 'Validé' : 'En cours' }}
              </span>
            </td>
            <td>
                <button class="btn-voir" @click="ouvrirInventaire(inventaire)">
                    Voir
                </button>
            </td>
            </tr>
        </tbody>
      </table>

      <div v-else class="vide">
        <h3>Aucun inventaire</h3>
        <p>Créez votre premier inventaire pour commencer.</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import api from '../services/api'

const inventaires = ref([])
const chargement = ref(false)
const erreur = ref('')
const message = ref('')

const afficherFormulaire = ref(false)
const nouveauNom = ref('')
const chargementCreation = ref(false)

// les variable de recherche
const recherche = ref('')

const totalInventaires = computed(() => inventaires.value.length)

const inventairesEnCours = computed(() =>
  inventaires.value.filter(i => i.statut === 'BROUILLON').length
)

const inventairesValides = computed(() =>
  inventaires.value.filter(i => i.statut === 'VALIDE').length
)

const inventairesFiltres = computed(() => {
  return inventaires.value.filter(inventaire =>
    inventaire.nom.toLowerCase().includes(recherche.value.toLowerCase())
  )
})

const inventaireSelectionne = ref(null)
const lignesInventaire = ref([])
const chargementDetail = ref(false)
const chargementValidation = ref(false)

// Récupérer les inventaires depuis Django
async function chargerInventaires() {
  chargement.value = true
  erreur.value = ''

  try {
    const reponse = await api.get('inventaires/')

    inventaires.value = Array.isArray(reponse.data)
      ? reponse.data
      : reponse.data.results || []

  } catch (error) {
    console.error(error)
    erreur.value = "Impossible de charger les inventaires."
  } finally {
    chargement.value = false
  }
}

// Créer un nouvel inventaire
async function creerInventaire() {
  if (!nouveauNom.value.trim()) return

  chargementCreation.value = true
  erreur.value = ''
  message.value = ''

  try {
    await api.post('inventaires/', {
      nom: nouveauNom.value.trim()
    })

    nouveauNom.value = ''
    afficherFormulaire.value = false

    message.value = "Inventaire créé avec succès."

    await chargerInventaires()

  } catch (error) {
    console.error(error)
    erreur.value = "Erreur lors de la création de l'inventaire."
  } finally {
    chargementCreation.value = false
  }
}

// Formater la date
function formaterDate(date) {
  return new Date(date).toLocaleDateString('fr-FR')
}

async function ouvrirInventaire(inventaire) {
  inventaireSelectionne.value = inventaire
  chargementDetail.value = true
  erreur.value = ''

  try {
    const reponse = await api.get(`inventaires/${inventaire.id}/`)

    lignesInventaire.value = reponse.data.lignes || []

  } catch (error) {
    console.error(error)
    erreur.value = "Impossible de charger le détail de l'inventaire."
  } finally {
    chargementDetail.value = false
  }
}


// fonction d'enregistrement
async function enregistrerComptage(ligne) {
  if (
    ligne.quantite_comptee === null ||
    ligne.quantite_comptee === '' ||
    !Number.isInteger(ligne.quantite_comptee) ||
    ligne.quantite_comptee < 0
  ) {
    erreur.value = "Saisis une quantité entière supérieure ou égale à zéro."
    return
  }

  erreur.value = ''
  message.value = ''

  try {
    const reponse = await api.patch(
      `lignes-inventaire/${ligne.id}/`,
      {
        quantite_comptee: ligne.quantite_comptee
      }
    )

    Object.assign(ligne, reponse.data)

    message.value = `Comptage de ${ligne.article_nom} enregistré.`

  } catch (error) {
    console.error(error)
    erreur.value = "Impossible d'enregistrer cette quantité."
  }
}


//fonction de validation
async function validerInventaire() {
  const nonComptes = lignesInventaire.value.filter(
    ligne => ligne.quantite_comptee === null
  )

  if (nonComptes.length > 0) {
    erreur.value = `Il reste ${nonComptes.length} article(s) à compter.`
    return
  }

  const confirmation = window.confirm(
    "Confirmer la validation ? Les stocks seront définitivement ajustés."
  )

  if (!confirmation) return

  chargementValidation.value = true
  erreur.value = ''
  message.value = ''

  try {
    const reponse = await api.post(
      `inventaires/${inventaireSelectionne.value.id}/valider/`
    )

    inventaireSelectionne.value = reponse.data.inventaire

    lignesInventaire.value = reponse.data.inventaire.lignes || []

    message.value = reponse.data.message

    await chargerInventaires()

  } catch (error) {
    console.error(error)

    erreur.value =
      error.response?.data?.detail ||
      "Impossible de valider cet inventaire."

  } finally {
    chargementValidation.value = false
  }
}

onMounted(() => {
  chargerInventaires()
})
</script>

<style scoped>

/* Styles pour les recherche */
.recherche-inventaire {
  margin-bottom: 20px;
}

.recherche-inventaire input {
  width: 100%;
  max-width: 450px;
  padding: 12px 15px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 14px;
  box-sizing: border-box;
}

/*Les statistique des inventaire*/
.statistiques-inventaires {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
  margin-bottom: 25px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 20px;
  background: white;
  border-radius: 10px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.stat-icon {
  font-size: 30px;
}

.stat-card p {
  margin: 0 0 8px;
  color: #777;
}

.stat-card h2 {
  margin: 0;
  font-size: 25px;
}

@media (max-width: 700px) {
  .statistiques-inventaires {
    grid-template-columns: 1fr;
    gap: 12px;
  }
}


/* <!--Validation des inventaire --> */
.validation-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
  padding: 18px;
  margin: 20px 0;
  background: #f8f9fa;
  border-radius: 8px;
}

.validation-section p {
  margin-bottom: 0;
  color: #777;
}

.btn-valider {
  background: #198754;
  font-weight: bold;
}

.btn-valider:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.inventaire-valide {
  padding: 15px;
  margin: 20px 0;
  background: #d1e7dd;
  color: #0f5132;
  border-radius: 8px;
  font-weight: bold;
}

@media (max-width: 600px) {
  .validation-section {
    align-items: flex-start;
    flex-direction: column;
  }
}

.ecart-positif {
  color: #198754;
  font-weight: bold;
}

.ecart-negatif {
  color: #dc3545;
  font-weight: bold;
}

.ecart-nul {
  color: #198754;
  font-weight: bold;
}

.btn-enregistrer {
  background: #0d6efd;
  padding: 7px 10px;
  margin-left: 6px;
  border-radius: 6px;
}

.detail-inventaire input {
  width: 90px;
  padding: 8px;
  border: 1px solid #ddd;
  border-radius: 6px;
}

.detail-inventaire {
  background: white;
  padding: 20px;
  border-radius: 10px;
  margin-bottom: 25px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
  margin-bottom: 20px;
}

.detail-header h2 {
  margin: 0 0 8px;
}

.detail-header p {
  color: #777;
  margin: 0;
}

.inventaires-page {
  padding: 24px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
  margin-bottom: 25px;
  margin-top: 50px;
}

.page-header h1 {
  margin: 0 0 8px;
}

.page-header p {
  color: #777;
  margin: 0;
}

button {
  padding: 11px 16px;
  border: none;
  border-radius: 7px;
  background: #198754;
  color: white;
  cursor: pointer;
}
.btn-voir {
  background: #0d6efd;
  padding: 7px 14px;
  border-radius: 6px;
}

.formulaire {
  background: rgb(199, 194, 194);
  padding: 20px;
  border-radius: 10px;
  margin-bottom: 25px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.formulaire h2 {
  margin-top: 0;
}

.formulaire label {
  display: block;
  margin-bottom: 8px;
}

.formulaire input {
  width: 100%;
  padding: 12px;
  border: 1px solid #ddd;
  border-radius: 7px;
  box-sizing: border-box;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 15px;
}

.form-actions button:first-child {
  background: #6c757d;
}

.table-container {
  background: white;
  border-radius: 10px;
  overflow-x: auto;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

table {
  width: 100%;
  border-collapse: collapse;
  min-width: 600px;
}

th,
td {
  padding: 15px;
  text-align: left;
  border-bottom: 1px solid #eee;
}

th {
  background: #f8f9fa;
}

.badge-valide,
.badge-brouillon {
  padding: 6px 10px;
  border-radius: 20px;
  font-size: 13px;
}

.badge-valide {
  background: #d1e7dd;
  color: #0f5132;
}

.badge-brouillon {
  background: #fff3cd;
  color: #856404;
}

.vide {
  text-align: center;
  padding: 40px 15px;
}

.message,
.erreur,
.succes {
  margin: 15px 0;
}

.erreur {
  color: #dc3545;
}

.succes {
  color: #198754;
}

@media (max-width: 600px) {
  .inventaires-page {
    padding: 15px;
  }

  .page-header {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>