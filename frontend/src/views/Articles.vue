
<template>
  <div class="page-articles">
    <header class="entete">
      <div>
        <p class="surtitre">GESTION COMMERCIALE</p>
        <h1>Articles & Services</h1>
        <p class="description">
          Gérez vos produits, vos services et vos prix de vente.
        </p>
      </div>

      <button class="bouton-principal" @click="ouvrirFormulaire()">
        + Nouvel article
      </button>
    </header>

    <div v-if="message" class="message" :class="typeMessage">
      {{ message }}
    </div>

    <section class="statistiques">
      <article class="carte-stat">
        <span>Total des articles</span>
        <strong>{{ articles.length }}</strong>
      </article>

      <article class="carte-stat">
        <span>Articles actifs</span>
        <strong>{{ articles.filter(a => a.actif).length }}</strong>
      </article>

      <article class="carte-stat">
        <span>Services</span>
        <strong>{{ articles.filter(a => a.est_un_service).length }}</strong>
      </article>
    </section>

    <section class="contenu">
      <div class="barre-outils">
        <input
          v-model="recherche"
          type="search"
          placeholder="Rechercher par référence ou nom..."
          class="champ-recherche"
        />

        <button class="bouton-secondaire" @click="chargerArticles">
          Actualiser
        </button>
      </div>

      <div v-if="chargement" class="etat">
        Chargement des articles...
      </div>

      <div v-else-if="erreur" class="etat erreur">
        {{ erreur }}
        <button @click="chargerArticles">Réessayer</button>
      </div>

      <div v-else-if="articlesFiltres.length === 0" class="etat">
        Aucun article trouvé. Clique sur « Nouvel article » pour commencer.
      </div>

      <div v-else class="tableau-conteneur">
        <table>
          <thead>
            <tr>
              <th>Référence</th>
              <th>Nom</th>
              <th>Type</th>
              <th>Unité</th>
              <th>Prix de vente</th>
              <th>Stock disponible</th>
              <th>Stock minimum</th>
              <th>État du stock</th>
              <th>Statut</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            <tr v-for="article in articlesFiltres" :key="article.id">
              <td class="reference">{{ article.reference }}</td>
              <td class="nom-article">{{ article.nom }}</td>
              <td>{{ article.est_un_service ? 'Service' : 'Produit' }}</td>
              <td>{{ article.unite }}</td>
              <td>{{ formaterPrix(article.prix_vente) }}</td>

              <td>
                {{ article.est_un_service ? '—' : article.stock_disponible }}
              </td>

              <td>
                {{ article.est_un_service ? '—' : article.stock_minimum }}
              </td>

              <td>
                <span
                  v-if="!article.est_un_service"
                  class="badge"
                  :class="{
                    rupture: article.etat_stock === 'Rupture',
                    faible: article.etat_stock === 'Stock faible',
                    normal: article.etat_stock === 'Normal'
                  }"
                >
                  {{ article.etat_stock }}
                </span>
                <span v-else>—</span>
              </td>

              <td>
                <span :class="article.actif ? 'badge actif' : 'badge inactif'">
                  {{ article.actif ? 'Actif' : 'Inactif' }}
                </span>
              </td>
              <td class="actions">
                <button
                  class="bouton-modifier"
                  @click="ouvrirFormulaire(article)"
                >
                  Modifier
                </button>
               <button
                :class="article.actif ? 'bouton-supprimer' : 'bouton-modifier'"
                @click="changerStatutArticle(article)"
              >
                {{ article.actif ? 'Désactiver' : 'Réactiver' }}
              </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Formulaire d'ajout et de modification -->
    <div v-if="formulaireOuvert" class="fond-modal" @click.self="fermerFormulaire">
      <section class="modal">
        <div class="entete-modal">
          <div>
            <p class="surtitre">CATALOGUE</p>
            <h2>{{ articleEnEdition ? 'Modifier l’article' : 'Nouvel article' }}</h2>
          </div>
          <button class="fermer" @click="fermerFormulaire">×</button>
        </div>

        <form @submit.prevent="enregistrerArticle">
          <label>
            Nom de l’article *
            <input v-model.trim="formulaire.nom" required maxlength="150" />
          </label>

          <div class="grille-formulaire">
            <label>
              Unité
              //La liste deroulante
              <select v-model="formulaire.unite">
                <option value="sac">Sac(s)</option>
                <option value="pièce">Pièce</option>
                <option value="kg">Kilogramme (kg)</option>
                <option value="g">Gramme (g)</option>
                <option value="litre">Litre</option>
                
                <option value="carton">Carton</option>
                <option value="boîte">Boîte</option>
                <option value="bidon">Bidon</option>
                <option value="service">Service</option>
              </select>
            </label>

            <label>
              Prix de vente (FCFA) *
              <input
                v-model="formulaire.prix_vente"
                type="number"
                step="1"
                min="0"
                required
              />
            </label>

            <label>
              Coût d’achat initial (FCFA)
              <input
                v-model="formulaire.cout_achat_initial"
                type="number"
                step="1"
                min="0"
                placeholder="Facultatif"
              />
            </label>

            <label>
              Stock minimum
              <input
                v-model="formulaire.stock_minimum"
                type="number"
                step="1"
                min="0"
                required
              />
            </label>
          </div>

          <label class="case-a-cocher">
            <input v-model="formulaire.est_un_service" type="checkbox" />
            Cet élément est un service et non un produit physique.
          </label>

          <label class="case-a-cocher">
            <input v-model="formulaire.actif" type="checkbox" />
            Article actif
          </label>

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

            <button type="submit" class="bouton-principal" :disabled="enregistrement">
              {{ enregistrement ? 'Enregistrement...' : 'Enregistrer' }}
            </button>
          </div>
        </form>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../services/api'

const articles = ref([])
const recherche = ref('')
// Filtres de l'historique
const rechercheMouvement = ref('')
const filtreTypeMouvement = ref('TOUS')
const dateDebut = ref('')
const dateFin = ref('')

const chargement = ref(false)
const enregistrement = ref(false)
const erreur = ref('')
const erreurFormulaire = ref('')
const message = ref('')
const typeMessage = ref('succes')
const formulaireOuvert = ref(false)
const articleEnEdition = ref(null)

function nouveauFormulaire() {
  return {
    nom: '',
    unite: 'sac',
    est_un_service: false,
    prix_vente: '0',
    cout_achat_initial: '',
    stock_minimum: '0',
    actif: true,
  }
}

const formulaire = ref(nouveauFormulaire())

const articlesFiltres = computed(() => {
  const terme = recherche.value.trim().toLowerCase()

  if (!terme) return articles.value

  return articles.value.filter((article) =>
    `${article.reference} ${article.nom}`.toLowerCase().includes(terme),
  )
})
const mouvementsFiltres = computed(() => {
  return mouvements.value.filter((mouvement) => {
    const terme = rechercheMouvement.value.trim().toLowerCase()

    const correspondRecherche =
      !terme ||
      `${mouvement.article_nom} ${mouvement.article_reference}`
        .toLowerCase()
        .includes(terme)

    const correspondType =
      filtreTypeMouvement.value === 'TOUS' ||
      mouvement.type_mouvement === filtreTypeMouvement.value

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

function formaterPrix(prix) {
  return new Intl.NumberFormat('fr-FR', {
    maximumFractionDigits: 0,
  }).format(Number(prix || 0)) + ' FCFA'
}

async function chargerArticles() {
  chargement.value = true
  erreur.value = ''

  try {
    const reponse = await api.get('articles/')
    articles.value = Array.isArray(reponse.data)
      ? reponse.data
      : reponse.data.results || []
  } catch (e) {
    erreur.value =
      "Impossible de charger les articles. Vérifie que Django fonctionne."
  } finally {
    chargement.value = false
  }
}

function ouvrirFormulaire(article = null) {
  articleEnEdition.value = article

  if (article) {
    formulaire.value = {
      nom: article.nom,
      unite: article.unite,
      est_un_service: article.est_un_service,
      prix_vente: String(article.prix_vente ?? 0),
      cout_achat_initial: article.cout_achat_initial ?? '',
      stock_minimum: String(article.stock_minimum ?? 0),
      actif: article.actif,
    }
  } else {
    formulaire.value = nouveauFormulaire()
  }

  erreurFormulaire.value = ''
  formulaireOuvert.value = true
}

function fermerFormulaire() {
  formulaireOuvert.value = false
  articleEnEdition.value = null
  erreurFormulaire.value = ''
}

async function enregistrerArticle() {
  enregistrement.value = true
  erreurFormulaire.value = ''

  const donnees = {
    nom: formulaire.value.nom,
    unite: formulaire.value.unite,
    est_un_service: formulaire.value.est_un_service,
    prix_vente: formulaire.value.prix_vente,
    cout_achat_initial:
      formulaire.value.cout_achat_initial === ''
        ? null
        : formulaire.value.cout_achat_initial,
    stock_minimum: formulaire.value.stock_minimum,
    actif: formulaire.value.actif,
  }

  try {
    if (articleEnEdition.value) {
      await api.put(`articles/${articleEnEdition.value.id}/`, donnees)
      afficherMessage('Article modifié avec succès.')
    } else {
      await api.post('articles/', donnees)
      afficherMessage('Article ajouté avec succès.')
    }

    fermerFormulaire()
    await chargerArticles()
  } catch (e) {
    const details = e.response?.data

    if (details && typeof details === 'object') {
      erreurFormulaire.value = Object.entries(details)
        .map(([champ, erreurs]) =>
          `${champ} : ${Array.isArray(erreurs) ? erreurs.join(', ') : erreurs}`,
        )
        .join(' | ')
    } else {
      erreurFormulaire.value =
        "Échec de l’enregistrement. Vérifie que le serveur Django fonctionne."
    }
  } finally {
    enregistrement.value = false
  }
}


async function changerStatutArticle(article) {
  const nouvelEtat = !article.actif
  const action = nouvelEtat ? 'réactiver' : 'désactiver'

  const confirmation = window.confirm(
    `Veux-tu vraiment ${action} l'article « ${article.nom} » ?`,
  )

  if (!confirmation) return

  try {
    await api.patch(`articles/${article.id}/`, {
      actif: nouvelEtat,
    })

    afficherMessage(
      nouvelEtat
        ? 'Article réactivé avec succès.'
        : 'Article désactivé avec succès.',
    )

    await chargerArticles()
  } catch (e) {
    afficherMessage(
      "Impossible de modifier le statut de l'article.",
      'erreur',
    )
  }
}



function afficherMessage(texte, type = 'succes') {
  message.value = texte
  typeMessage.value = type

  window.setTimeout(() => {
    message.value = ''
  }, 4000)
}

onMounted(chargerArticles)
</script>

<style scoped>
* {
  box-sizing: border-box;
}

.page-articles {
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
  margin-bottom: 28px;
  margin-top: 50px;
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
  margin: 8px 0 0;
  color: #64748b;
  font-size: 14px;
}

.bouton-principal,
.bouton-secondaire,
.bouton-modifier,
.bouton-supprimer {
  border: none;
  border-radius: 9px;
  padding: 11px 15px;
  cursor: pointer;
  font-weight: 700;
  font-size: 13px;
}

.bouton-principal {
  background: #2563eb;
  color: white;
}

.bouton-principal:hover {
  background: #1d4ed8;
}

.bouton-principal:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.bouton-secondaire {
  background: white;
  color: #334155;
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

.contenu {
  padding: 22px;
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
  outline: none;
}

.champ-recherche:focus,
input:focus,
select:focus {
  border-color: #2563eb;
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

.nom-article {
  font-weight: 700;
}

.badge {
  display: inline-block;
  border-radius: 20px;
  padding: 5px 9px;
  font-size: 11px;
  font-weight: 700;
}

.actif {
  background: #dcfce7;
  color: #166534;
}

.inactif {
  background: #fee2e2;
  color: #991b1b;
}


.rupture {
  background: #fee2e2;
  color: #991b1b;
}

.faible {
  background: #fef3c7;
  color: #92400e;
}

.normal {
  background: #dcfce7;
  color: #166534;
}


.actions {
  display: flex;
  gap: 7px;
}

.bouton-modifier {
  background: #eff6ff;
  color: #1d4ed8;
  padding: 8px 10px;
}

.bouton-supprimer {
  background: #fef2f2;
  color: #b91c1c;
  padding: 8px 10px;
}

.etat {
  padding: 40px 15px;
  text-align: center;
  color: #64748b;
}

.erreur,
.erreur-formulaire {
  color: #b91c1c;
}

.erreur button {
  display: block;
  margin: 12px auto 0;
  padding: 8px 12px;
  cursor: pointer;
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
  width: min(100%, 620px);
  max-height: 90vh;
  overflow-y: auto;
  background: white;
  border-radius: 16px;
  padding: 26px;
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
  border: none;
  background: #f1f5f9;
  border-radius: 8px;
  width: 35px;
  height: 35px;
  font-size: 24px;
  cursor: pointer;
}

form label {
  display: block;
  margin-bottom: 17px;
  font-size: 13px;
  font-weight: 700;
  color: #334155;
}

form input:not([type='checkbox']),
form select {
  display: block;
  width: 100%;
  margin-top: 8px;
  padding: 12px;
  border: 1px solid #dbe2ea;
  border-radius: 8px;
  font-size: 14px;
  background: white;
  outline: none;
}

.grille-formulaire {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 15px;
}

.case-a-cocher {
  display: flex;
  align-items: center;
  gap: 9px;
}

.case-a-cocher input {
  width: 16px;
  height: 16px;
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

@media (max-width: 700px) {
  .page-articles {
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

  .grille-formulaire {
    grid-template-columns: 1fr;
  }

  .modal {
    padding: 19px;
  }
}
</style>

