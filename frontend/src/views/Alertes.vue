<template>
  <div class="page-alertes">
    <header class="entete">
      <div>
        <p class="surtitre">GESTION DES STOCKS</p>
        <h1>Alertes de stock</h1>
        <p class="description">
          Identifiez les articles à réapprovisionner.
        </p>
      </div>

      <button class="bouton-actualiser" @click="chargerArticles">
        Actualiser
      </button>
    </header>

    <div v-if="erreur" class="message-erreur">
      {{ erreur }}
    </div>

    <section class="statistiques">
      <article class="carte-stat">
        <span>Ruptures de stock</span>
        <strong class="texte-rouge">{{ nombreRuptures }}</strong>
      </article>

      <article class="carte-stat">
        <span>Stocks faibles</span>
        <strong class="texte-orange">{{ nombreStocksFaibles }}</strong>
      </article>

      <article class="carte-stat">
        <span>Total des alertes</span>
        <strong>{{ articlesEnAlerte.length }}</strong>
      </article>
    </section>

    <section class="contenu">
      <div class="barre-outils">
        <input
          v-model="recherche"
          type="search"
          placeholder="Rechercher un article..."
          class="champ-recherche"
        />

        <select v-model="filtre" class="champ-filtre">
          <option value="TOUTES">Toutes les alertes</option>
          <option value="Rupture">Ruptures de stock</option>
          <option value="Stock faible">Stocks faibles</option>
        </select>
      </div>

      <div v-if="chargement" class="etat">
        Chargement des alertes...
      </div>

      <div v-else-if="!articlesEnAlerteFiltres.length" class="etat-vide">
        <div class="icone-vide">✓</div>
        <h2>Aucune alerte à afficher</h2>
        <p>
          Aucun article ne correspond aux alertes sélectionnées.
        </p>
      </div>

      <div v-else class="tableau-conteneur">
        <table>
          <thead>
            <tr>
              <th>Référence</th>
              <th>Article</th>
              <th>Stock disponible</th>
              <th>Stock minimum</th>
              <th>État</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="article in articlesEnAlerteFiltres"
              :key="article.id"
            >
              <td class="reference">{{ article.reference }}</td>
              <td class="nom-article">{{ article.nom }}</td>
              <td class="quantite">
                {{ article.stock_disponible }}
                {{ article.unite }}
              </td>
              <td>
                {{ article.stock_minimum }}
                {{ article.unite }}
              </td>
              <td>
                <span
                  class="badge"
                  :class="article.etat_stock === 'Rupture' ? 'rupture' : 'faible'"
                >
                  {{ article.etat_stock }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../services/api'

const articles = ref([])
const recherche = ref('')
const filtre = ref('TOUTES')
const chargement = ref(false)
const erreur = ref('')

const articlesEnAlerte = computed(() => {
  return articles.value.filter((article) => {
    if (!article.actif || article.est_un_service) {
      return false
    }

    return (
      article.etat_stock === 'Rupture' ||
      article.etat_stock === 'Stock faible'
    )
  })
})

const nombreRuptures = computed(() => {
  return articlesEnAlerte.value.filter(
    (article) => article.etat_stock === 'Rupture',
  ).length
})

const nombreStocksFaibles = computed(() => {
  return articlesEnAlerte.value.filter(
    (article) => article.etat_stock === 'Stock faible',
  ).length
})

const articlesEnAlerteFiltres = computed(() => {
  const terme = recherche.value.trim().toLowerCase()

  return articlesEnAlerte.value.filter((article) => {
    const correspondRecherche =
      `${article.reference} ${article.nom}`
        .toLowerCase()
        .includes(terme)

    const correspondFiltre =
      filtre.value === 'TOUTES' ||
      article.etat_stock === filtre.value

    return correspondRecherche && correspondFiltre
  })
})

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
      "Impossible de charger les alertes. Vérifie que Django fonctionne."
  } finally {
    chargement.value = false
  }
}

onMounted(chargerArticles)
</script>

<style scoped>
* {
  box-sizing: border-box;
}

.page-alertes {
  min-height: 100vh;
  padding: 30px;
  padding-bottom: 100px;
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
  margin-top: 8px;
  color: #64748b;
  font-size: 14px;
}

.bouton-actualiser {
  border: 1px solid #dbe2ea;
  border-radius: 9px;
  padding: 11px 15px;
  background: white;
  cursor: pointer;
  font-weight: 700;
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

.texte-rouge {
  color: #dc2626;
}

.texte-orange {
  color: #d97706;
}

.contenu {
  padding: 22px;
}

.barre-outils {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.champ-recherche,
.champ-filtre {
  padding: 12px 14px;
  border: 1px solid #dbe2ea;
  border-radius: 9px;
  background: white;
  font-size: 14px;
}

.champ-recherche {
  flex: 1;
  min-width: 0;
}

.champ-filtre {
  max-width: 220px;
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

.quantite {
  font-weight: 700;
}

.badge {
  display: inline-block;
  border-radius: 20px;
  padding: 6px 10px;
  font-size: 11px;
  font-weight: 700;
}

.rupture {
  background: #fee2e2;
  color: #991b1b;
}

.faible {
  background: #fef3c7;
  color: #92400e;
}

.etat,
.etat-vide {
  padding: 40px 15px;
  text-align: center;
  color: #64748b;
}

.etat-vide h2 {
  color: #172033;
}

.icone-vide {
  display: inline-grid;
  place-items: center;
  width: 45px;
  height: 45px;
  border-radius: 50%;
  background: #dcfce7;
  color: #166534;
  font-size: 25px;
}

.message-erreur {
  padding: 12px;
  margin-bottom: 20px;
  border-radius: 8px;
  background: #fee2e2;
  color: #991b1b;
}

@media (max-width: 700px) {
  .page-alertes {
    padding: 18px 12px 100px;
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

  .champ-filtre {
    max-width: none;
  }
}
</style>