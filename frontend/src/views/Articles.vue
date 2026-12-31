
<template>
  <main class="page-articles">
    <PageHeader
      title="Articles et services"
      description="Gérez le catalogue, les références et les prix de vente."
      eyebrow="Catalogue"
    >
      <template #actions>
        <BaseButton icon="plus" @click="ouvrirFormulaire()">Nouvel article</BaseButton>
      </template>
    </PageHeader>

    <section class="statistiques" aria-label="Indicateurs du catalogue">
      <StatCard title="Articles" :value="articles.length" :loading="chargement" icon="box" />
      <StatCard title="Articles actifs" :value="articles.filter(article => article.actif).length" :loading="chargement" tone="positive" icon="check" />
      <StatCard title="Services" :value="articles.filter(article => article.est_un_service).length" :loading="chargement" icon="info" />
    </section>

    <section class="section-catalogue" aria-label="Catalogue des articles">
      <SearchFilterBar
        v-model="recherche"
        label="Rechercher un article"
        placeholder="Référence ou nom de l’article"
        :loading="chargement"
      >
        <template #actions>
          <BaseButton variant="secondary" icon="refresh" :loading="chargement" @click="chargerArticles">Actualiser</BaseButton>
        </template>
      </SearchFilterBar>

      <StatePanel v-if="erreur" state="error" title="Catalogue indisponible" :message="erreur" @retry="chargerArticles" />
      <DataTable
        v-else
        :columns="[
          { key: 'reference', label: 'Référence' },
          { key: 'nom', label: 'Article' },
          { key: 'type', label: 'Type' },
          { key: 'unite', label: 'Unité' },
          { key: 'prix_vente', label: 'Prix de vente', align: 'right' },
          { key: 'stock_disponible', label: 'Stock', align: 'right' },
          { key: 'stock_minimum', label: 'Minimum', align: 'right' },
          { key: 'etat_stock', label: 'État du stock' },
          { key: 'statut', label: 'Statut' },
          { key: 'actions', label: 'Actions' },
        ]"
        :rows="articlesFiltres"
        row-key="id"
        caption="Articles et services de l’entreprise"
        :loading="chargement"
        empty-title="Aucun article trouvé"
        empty-message="Ajoutez un article ou modifiez votre recherche."
      >
        <template #cell-reference="{ row }"><strong class="reference">{{ row.reference }}</strong></template>
        <template #cell-nom="{ row }"><strong>{{ row.nom }}</strong></template>
        <template #cell-type="{ row }">{{ row.est_un_service ? 'Service' : 'Produit' }}</template>
        <template #cell-prix_vente="{ row }">{{ formaterPrix(row.prix_vente) }}</template>
        <template #cell-stock_disponible="{ row }">{{ row.est_un_service ? '—' : row.stock_disponible }}</template>
        <template #cell-stock_minimum="{ row }">{{ row.est_un_service ? '—' : row.stock_minimum }}</template>
        <template #cell-etat_stock="{ row }">
          <BaseBadge v-if="!row.est_un_service" :variant="row.etat_stock === 'Rupture' ? 'danger' : row.etat_stock === 'Stock faible' ? 'warning' : 'success'">{{ row.etat_stock }}</BaseBadge>
          <span v-else>—</span>
        </template>
        <template #cell-statut="{ row }"><BaseBadge :variant="row.actif ? 'success' : 'neutral'" dot>{{ row.actif ? 'Actif' : 'Inactif' }}</BaseBadge></template>
        <template #cell-actions="{ row }">
          <div class="actions-ligne">
            <BaseButton size="sm" variant="secondary" icon="edit" @click="ouvrirFormulaire(row)">Modifier</BaseButton>
            <BaseButton size="sm" :variant="row.actif ? 'danger' : 'ghost'" @click="changerStatutArticle(row)">{{ row.actif ? 'Désactiver' : 'Réactiver' }}</BaseButton>
          </div>
        </template>
      </DataTable>
    </section>

    <BaseModal
      v-model:open="formulaireOuvert"
      :title="articleEnEdition ? 'Modifier l’article' : 'Nouvel article'"
      description="Les champs marqués d’un astérisque sont obligatoires."
      size="md"
    >
      <form class="formulaire-article" @submit.prevent="enregistrerArticle">
        <FormField label="Nom de l’article" required>
          <template #default="{ id, describedBy, invalid, required }">
            <input :id="id" v-model.trim="formulaire.nom" data-autofocus maxlength="150" :required="required" :aria-describedby="describedBy" :aria-invalid="invalid || undefined">
          </template>
        </FormField>
        <div class="grille-formulaire">
          <FormField label="Unité">
            <template #default="{ id }">
              <select :id="id" v-model="formulaire.unite">
                <option value="sac">Sac(s)</option><option value="pièce">Pièce</option><option value="kg">Kilogramme (kg)</option><option value="g">Gramme (g)</option><option value="litre">Litre</option><option value="carton">Carton</option><option value="boîte">Boîte</option><option value="bidon">Bidon</option><option value="service">Service</option>
              </select>
            </template>
          </FormField>
          <FormField label="Prix de vente (FCFA)" required>
            <template #default="{ id, required }"><input :id="id" v-model="formulaire.prix_vente" type="number" min="0" step="1" :required="required"></template>
          </FormField>
          <FormField label="Coût d’achat initial (FCFA)" help="Facultatif">
            <template #default="{ id }"><input :id="id" v-model="formulaire.cout_achat_initial" type="number" min="0" step="1" placeholder="Facultatif"></template>
          </FormField>
          <FormField label="Stock minimum" required>
            <template #default="{ id, required }"><input :id="id" v-model="formulaire.stock_minimum" type="number" min="0" step="1" :required="required"></template>
          </FormField>
        </div>
        <label class="case-option"><input v-model="formulaire.est_un_service" type="checkbox"> <span>Il s’agit d’un service sans stock physique.</span></label>
        <label class="case-option"><input v-model="formulaire.actif" type="checkbox"> <span>Article actif</span></label>
        <p v-if="erreurFormulaire" class="erreur-formulaire" role="alert">{{ erreurFormulaire }}</p>
        <div class="actions-formulaire">
          <BaseButton variant="secondary" :disabled="enregistrement" @click="fermerFormulaire">Annuler</BaseButton>
          <BaseButton type="submit" :loading="enregistrement">Enregistrer</BaseButton>
        </div>
      </form>
    </BaseModal>

    <ConfirmDialog
      v-model:open="confirmationStatutOuverte"
      :title="articleStatutEnAttente?.actif ? 'Désactiver cet article ?' : 'Réactiver cet article ?'"
      :message="articleStatutEnAttente ? 'Confirmer le changement de statut de « ' + articleStatutEnAttente.nom + ' » ?' : ''"
      :destructive="Boolean(articleStatutEnAttente?.actif)"
      :loading="changementStatutEnCours"
      @confirm="confirmerChangementStatut"
    />
    <Toast :show="Boolean(message)" :message="message" :variant="typeMessage === 'erreur' ? 'error' : 'success'" @dismiss="message = ''" />
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  BaseBadge,
  BaseButton,
  BaseModal,
  ConfirmDialog,
  DataTable,
  FormField,
  PageHeader,
  SearchFilterBar,
  StatePanel,
  StatCard,
  Toast,
} from '../components/ui/index.js'
import api from '../services/api'

defineOptions({ name: 'VueCatalogueArticles' })

const articles = ref([])
const recherche = ref('')

const chargement = ref(false)
const enregistrement = ref(false)
const erreur = ref('')
const erreurFormulaire = ref('')
const message = ref('')
const typeMessage = ref('succes')
const formulaireOuvert = ref(false)
const articleEnEdition = ref(null)
const articleStatutEnAttente = ref(null)
const confirmationStatutOuverte = ref(false)
const changementStatutEnCours = ref(false)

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
  } catch {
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


// L’activation et la désactivation restent le PATCH existant, précédé d’une confirmation accessible.
function changerStatutArticle(article) {
  articleStatutEnAttente.value = article
  confirmationStatutOuverte.value = true
}

async function confirmerChangementStatut() {
  const article = articleStatutEnAttente.value
  if (!article || changementStatutEnCours.value) return

  changementStatutEnCours.value = true
  const nouvelEtat = !article.actif

  try {
    await api.patch(`articles/${article.id}/`, { actif: nouvelEtat })
    afficherMessage(nouvelEtat ? 'Article réactivé avec succès.' : 'Article désactivé avec succès.')
    confirmationStatutOuverte.value = false
    articleStatutEnAttente.value = null
    await chargerArticles()
  } catch {
    afficherMessage("Impossible de modifier le statut de l'article.", 'erreur')
  } finally {
    changementStatutEnCours.value = false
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
.page-articles { display: grid; gap: var(--gf-space-6); min-width: 0; }
.statistiques { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr)); gap: var(--gf-space-4); }
.section-catalogue { display: grid; min-width: 0; gap: var(--gf-space-4); padding: var(--gf-space-5); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.reference { color: var(--gf-color-brand-700); }
.actions-ligne { display: flex; flex-wrap: wrap; gap: var(--gf-space-2); }
.formulaire-article { display: grid; gap: var(--gf-space-4); }
.grille-formulaire { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--gf-space-4); }
.case-option { display: flex; align-items: flex-start; gap: var(--gf-space-2); color: #33443a; font-size: var(--gf-text-sm); }
.case-option input { width: 1.1rem; height: 1.1rem; flex: 0 0 auto; margin: 0.15rem 0 0; accent-color: var(--gf-color-brand-700); }
.erreur-formulaire { margin: 0; color: var(--gf-color-danger); font-size: var(--gf-text-sm); overflow-wrap: anywhere; }
.actions-formulaire { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: var(--gf-space-2); padding-top: var(--gf-space-2); }
@media (max-width: 47.999rem) { .page-articles { gap: var(--gf-space-4); } .section-catalogue { padding: var(--gf-space-3); } .grille-formulaire { grid-template-columns: 1fr; } .actions-ligne { width: 100%; } .actions-ligne :deep(button) { flex: 1 1 auto; } .actions-formulaire :deep(button) { flex: 1 1 8rem; } }
</style>

