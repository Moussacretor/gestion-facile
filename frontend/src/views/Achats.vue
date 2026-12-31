<template>
  <main class="transactions-page">
    <PageHeader title="Achats" eyebrow="Approvisionnements" description="Suivez les achats, les paiements et les dettes fournisseurs.">
      <template #actions><BaseBadge variant="neutral">FCFA</BaseBadge><BaseButton icon="plus" size="lg" @click="afficherFormulaire = true">Nouvel achat</BaseButton></template>
    </PageHeader>

    <section class="transaction-stats" aria-label="Indicateurs des achats">
      <StatCard title="Total des achats" :value="`${formaterMontant(totalAchats)} FCFA`" icon="purchase" :loading="chargement" />
      <StatCard title="Achats du mois" :value="`${formaterMontant(achatsDuMois)} FCFA`" icon="calendar" :loading="chargement" />
      <StatCard title="Montant payé" :value="`${formaterMontant(totalPaye)} FCFA`" icon="check" tone="positive" :loading="chargement" />
      <StatCard title="Reste à payer" :value="`${formaterMontant(totalResteAPayer)} FCFA`" icon="wallet" tone="warning" :loading="chargement" />
    </section>

    <nav class="transaction-tabs" aria-label="Affichage des achats"><BaseButton :variant="afficherListeAchats ? 'primary' : 'secondary'" @click="afficherListeAchats = !afficherListeAchats; afficherHistorique = false">{{ afficherListeAchats ? 'Masquer la liste' : 'Liste des achats' }}</BaseButton><BaseButton :variant="afficherHistorique ? 'primary' : 'secondary'" @click="afficherHistorique = !afficherHistorique; afficherListeAchats = false">{{ afficherHistorique ? 'Masquer l’historique' : 'Historique' }}</BaseButton></nav>

    <section class="transaction-panel">
      <SearchFilterBar v-model="rechercheAchat" placeholder="Rechercher par numéro ou fournisseur…" :loading="chargement" show-clear @clear="reinitialiserFiltresAchats">
        <template #filters><label class="sr-only" for="achat-periode">Période</label><select id="achat-periode" v-model="filtrePeriode"><option value="tous">Toutes les périodes</option><option value="aujourd_hui">Aujourd’hui</option><option value="cette_semaine">Cette semaine</option><option value="ce_mois">Ce mois-ci</option><option value="mois_precedent">Mois précédent</option><option value="cette_annee">Cette année</option><option value="personnalise">Période personnalisée</option></select><label class="sr-only" for="achat-statut">Statut de paiement</label><select id="achat-statut" v-model="filtreStatut"><option value="tous">Tous les statuts</option><option value="payee">Payée</option><option value="partielle">Partiellement payée</option><option value="impayee">Impayée</option></select><template v-if="filtrePeriode === 'personnalise'"><label class="date-filter">Du <input v-model="dateDebut" type="date"></label><label class="date-filter">Au <input v-model="dateFin" type="date"></label></template></template>
      </SearchFilterBar>
      <StatePanel v-if="erreur" state="error" title="Chargement impossible" :message="erreur" @retry="chargerDonnees" />
      <StatePanel v-else-if="!afficherListeAchats && !afficherHistorique" state="empty" title="Choisissez une vue" message="Ouvrez la liste des achats ou leur historique pour consulter les opérations." />
      <DataTable v-else :columns="colonnesAchats" :rows="achatsFiltres" row-key="id" :caption="afficherHistorique ? 'Historique des achats' : 'Liste des achats'" :loading="chargement" empty-title="Aucun achat trouvé" empty-message="Essayez une autre recherche ou modifiez les filtres.">
        <template #cell-numero="{ row }"><button class="table-link" type="button" @click="ouvrirDetailsAchat(row)">{{ row.numero }}</button></template>
        <template #cell-fournisseur_nom="{ row }">{{ row.fournisseur_nom || '—' }}</template>
        <template #cell-date_achat="{ row }">{{ new Date(row.date_achat).toLocaleDateString('fr-FR') }}</template>
        <template #cell-montant_total="{ row }"><strong>{{ formaterMontant(row.montant_total) }} FCFA</strong></template>
        <template #cell-montant_paye="{ row }">{{ formaterMontant(row.montant_paye) }} FCFA</template>
        <template #cell-reste_a_payer="{ row }"><strong :class="Number(row.reste_a_payer) > 0 ? 'warning-value' : 'positive-value'">{{ formaterMontant(row.reste_a_payer) }} FCFA</strong></template>
        <template #cell-statut="{ row }"><BaseBadge :variant="Number(row.reste_a_payer) <= 0 ? 'success' : Number(row.montant_paye) > 0 ? 'warning' : 'danger'" dot>{{ Number(row.reste_a_payer) <= 0 ? 'Payée' : Number(row.montant_paye) > 0 ? 'Partiellement payée' : 'Impayée' }}</BaseBadge></template>
        <template #cell-actions="{ row }"><div class="row-actions"><BaseButton size="sm" variant="secondary" @click="ouvrirDetailsAchat(row)">Détails</BaseButton><BaseButton size="sm" variant="ghost" @click="ouvrirModification(row)">Modifier</BaseButton><BaseButton size="sm" variant="danger" @click="supprimerAchat(row)">Supprimer</BaseButton></div></template>
      </DataTable>
    </section>

    <BaseModal v-model:open="afficherDetailsAchat" title="Détails de l’achat" :description="achatSelectionne?.numero || ''" size="lg">
      <template v-if="achatSelectionne"><dl class="detail-grid"><div><dt>Fournisseur</dt><dd>{{ achatSelectionne.fournisseur_nom }}</dd></div><div><dt>Date d’achat</dt><dd>{{ new Date(achatSelectionne.date_achat).toLocaleDateString('fr-FR') }}</dd></div><div><dt>Numéro d’achat</dt><dd>{{ achatSelectionne.numero }}</dd></div></dl><h3 class="subsection-title">Articles achetés</h3><div class="line-list"><div v-for="ligne in achatSelectionne.lignes" :key="ligne.id" class="line-item"><div><strong>{{ ligne.article_nom || ligne.article?.nom || 'Article' }}</strong><span>{{ ligne.quantite }} × {{ formaterMontant(ligne.prix_unitaire) }} FCFA</span></div><strong>{{ (Number(ligne.quantite) * Number(ligne.prix_unitaire)).toLocaleString('fr-FR') }} FCFA</strong></div></div><dl class="financial-summary"><div><dt>Montant total</dt><dd>{{ formaterMontant(achatSelectionne.montant_total) }} FCFA</dd></div><div><dt>Montant payé</dt><dd class="positive-value">{{ formaterMontant(achatSelectionne.montant_paye) }} FCFA</dd></div><div><dt>Reste à payer</dt><dd class="warning-value">{{ formaterMontant(achatSelectionne.reste_a_payer) }} FCFA</dd></div></dl><div class="panel-heading payment-heading"><h3 class="subsection-title">Historique des paiements</h3><BaseButton v-if="Number(achatSelectionne.reste_a_payer) > 0" size="sm" @click="ouvrirFormulairePaiement">Ajouter un paiement</BaseButton></div><StatePanel v-if="chargementPaiements" state="loading" message="Chargement des paiements…" /><StatePanel v-else-if="erreurPaiement" state="error" title="Historique indisponible" :message="erreurPaiement" /><StatePanel v-else-if="paiementsAchat.length === 0" state="empty" title="Aucun paiement" message="Aucun paiement n’est enregistré pour cet achat." /><div v-else class="line-list"><div v-for="paiement in paiementsAchat" :key="paiement.id" class="line-item"><div><strong>{{ formaterMontant(paiement.montant) }} FCFA</strong><span>{{ paiement.mode_paiement }} · {{ new Date(paiement.date_paiement).toLocaleString('fr-FR') }}</span><small v-if="paiement.observation">{{ paiement.observation }}</small></div></div></div></template>
      <template #footer><BaseButton variant="secondary" @click="fermerDetailsAchat">Fermer</BaseButton><BaseButton variant="secondary" @click="ouvrirModification(achatSelectionne)">Modifier l’achat</BaseButton></template>
    </BaseModal>

    <BaseModal v-model:open="afficherFormulairePaiement" title="Enregistrer un paiement" :description="achatSelectionne?.numero || ''" size="md"><template v-if="achatSelectionne"><form class="transaction-form" @submit.prevent="enregistrerPaiement"><div class="payment-callout"><span>Reste à payer</span><strong>{{ formaterMontant(achatSelectionne.reste_a_payer) }} FCFA</strong></div><FormField label="Montant du paiement (FCFA)" required><template #default="{ id }"><input :id="id" v-model.number="nouveauPaiement.montant" type="number" min="1" :max="Number(achatSelectionne.reste_a_payer)" required placeholder="Montant versé"></template></FormField><FormField label="Mode de paiement" required><template #default="{ id }"><select :id="id" v-model="nouveauPaiement.mode_paiement"><option value="ESPECES">Espèces</option><option value="BANQUE">Banque</option><option value="MOBILE_MONEY">Mobile Money</option></select></template></FormField><FormField label="Observation" help="Facultative"><template #default="{ id }"><textarea :id="id" v-model="nouveauPaiement.observation" rows="3" placeholder="Ajouter une remarque…"></textarea></template></FormField><p v-if="erreurPaiement" class="inline-error" role="alert">{{ erreurPaiement }}</p></form></template><template #footer><BaseButton variant="secondary" @click="fermerFormulairePaiement">Annuler</BaseButton><BaseButton :loading="chargementPaiements" loading-label="Enregistrement…" @click="enregistrerPaiement">Enregistrer le paiement</BaseButton></template></BaseModal>

    <BaseModal v-model:open="afficherFormulaire" :title="achatEnModification ? 'Modifier l’achat' : 'Nouvel achat'" description="Sélectionnez le fournisseur et les articles à approvisionner." size="xl"><div class="transaction-form"><FormField label="Fournisseur" required><template #default="{ id }"><select :id="id" v-model.number="fournisseurSelectionne" required><option value="" disabled>Sélectionner un fournisseur</option><option v-for="fournisseur in fournisseurs" :key="fournisseur.id" :value="fournisseur.id">{{ fournisseur.nom }}</option></select></template></FormField><div class="panel-heading"><div><h3 class="subsection-title">Articles achetés</h3><p class="muted-copy">Saisissez la quantité et le prix unitaire de chaque ligne.</p></div><BaseButton size="sm" variant="secondary" icon="plus" @click="ajouterLigne">Ajouter un article</BaseButton></div><div class="line-editor"><div v-for="(ligne, index) in lignesAchat" :key="index" class="purchase-line"><FormField label="Article" required><template #default="{ id }"><select :id="id" v-model.number="ligne.article" @change="changerArticle(index)" required><option value="" disabled>Sélectionner un article</option><option v-for="article in articles" :key="article.id" :value="article.id">{{ article.nom }}</option></select></template></FormField><FormField label="Quantité" required><template #default="{ id }"><input :id="id" v-model.number="ligne.quantite" type="number" min="1" required></template></FormField><FormField label="Prix unitaire (FCFA)" required><template #default="{ id }"><input :id="id" v-model.number="ligne.prix_unitaire" type="number" min="0" required></template></FormField><div class="line-total"><span>Sous-total</span><strong>{{ (Number(ligne.quantite) * Number(ligne.prix_unitaire)).toLocaleString('fr-FR') }} FCFA</strong></div><BaseButton variant="ghost" size="sm" aria-label="Retirer cet article" @click="supprimerLigne(index)">Retirer</BaseButton></div></div><StatePanel v-if="lignesAchat.length === 0" state="empty" title="Ajoutez un article" message="Une ligne est nécessaire pour enregistrer l’achat."><template #actions><BaseButton size="sm" @click="ajouterLigne">Ajouter un article</BaseButton></template></StatePanel><dl class="financial-summary checkout-summary"><div><dt>Montant total</dt><dd>{{ formaterMontant(montantTotal) }} FCFA</dd></div><FormField label="Montant payé (FCFA)"><template #default="{ id }"><input :id="id" v-model.number="montantPaye" type="number" min="0" :max="montantTotal"></template></FormField><div><dt>Reste à payer</dt><dd class="warning-value">{{ formaterMontant(resteAPayer) }} FCFA</dd></div><FormField label="Mode de paiement"><template #default="{ id }"><select :id="id" v-model="modePaiement"><option value="ESPECES">Espèces</option><option value="BANQUE">Banque</option><option value="MOBILE_MONEY">Mobile Money</option></select></template></FormField></dl><p v-if="erreur" class="inline-error" role="alert">{{ erreur }}</p></div><template #footer><BaseButton variant="secondary" @click="fermerFormulaire">Annuler</BaseButton><BaseButton :loading="chargement" loading-label="Enregistrement…" @click="enregistrerAchat">{{ achatEnModification ? 'Enregistrer les modifications' : 'Enregistrer l’achat' }}</BaseButton></template></BaseModal>
    <ConfirmDialog v-model:open="confirmationSuppression" title="Supprimer cet achat ?" :message="achatASupprimer ? `L’achat ${achatASupprimer.numero} sera supprimé si les règles métier l’autorisent.` : 'Confirmer la suppression de cet achat.'" confirm-label="Supprimer l’achat" destructive :loading="suppressionEnCours" loading-label="Suppression…" @confirm="confirmerSuppressionAchat" />
    <Toast :show="notification.show" :message="notification.message" :variant="notification.variant" @dismiss="notification.show = false" />
  </main>
</template>

<script setup>
defineOptions({ name: 'VueGestionAchats' })

import { ref, computed, onMounted } from 'vue'
import api from '../services/api'
import PageHeader from '../components/ui/PageHeader.vue'
import BaseButton from '../components/ui/BaseButton.vue'
import BaseBadge from '../components/ui/BaseBadge.vue'
import StatCard from '../components/ui/StatCard.vue'
import SearchFilterBar from '../components/ui/SearchFilterBar.vue'
import DataTable from '../components/ui/DataTable.vue'
import StatePanel from '../components/ui/StatePanel.vue'
import BaseModal from '../components/ui/BaseModal.vue'
import FormField from '../components/ui/FormField.vue'
import ConfirmDialog from '../components/ui/ConfirmDialog.vue'
import Toast from '../components/ui/Toast.vue'

const afficherHistorique = ref(false)
const afficherListeAchats = ref(false)
const afficherFormulaire = ref(false)
// L'achat ciblé est gardé en mémoire jusqu'à la confirmation explicite.
const achatASupprimer = ref(null)
const confirmationSuppression = ref(false)
const suppressionEnCours = ref(false)
const notification = ref({ show: false, message: '', variant: 'info' })
const notifier = (message, variant = 'info') => {
    notification.value = { show: true, message: String(message), variant }
}

const colonnesAchats = [
    { key: 'numero', label: 'Achat' },
    { key: 'fournisseur_nom', label: 'Fournisseur' },
    { key: 'date_achat', label: 'Date' },
    { key: 'montant_total', label: 'Montant total', align: 'right' },
    { key: 'montant_paye', label: 'Payé', align: 'right' },
    { key: 'reste_a_payer', label: 'Reste', align: 'right' },
    { key: 'statut', label: 'Paiement' },
    { key: 'actions', label: 'Actions', align: 'right' },
]

const reinitialiserFiltresAchats = () => {
    rechercheAchat.value = ''
    filtrePeriode.value = 'tous'
    filtreStatut.value = 'tous'
    dateDebut.value = ''
    dateFin.value = ''
}

// Données récupérées depuis Django
const fournisseurs = ref([])
const articles = ref([])
const achats = ref([])

// Recherche et filtres des achats
const rechercheAchat = ref('')
const filtrePeriode = ref('tous')
const filtreStatut = ref('tous')

const dateDebut = ref('')
const dateFin = ref('')

// Achats filtrés selon la recherche, la période et le statut
const achatsFiltres = computed(() => {
    let resultat = [...achats.value]

    // 1. Recherche par numéro ou nom du fournisseur
    const recherche = rechercheAchat.value.trim().toLowerCase()

    if (recherche) {
        resultat = resultat.filter(achat =>
            String(achat.numero ?? '').toLowerCase().includes(recherche) ||
            String(achat.fournisseur_nom ?? '').toLowerCase().includes(recherche)
        )
    }

    // 2. Filtrage par période
    const maintenant = new Date()
    maintenant.setHours(0, 0, 0, 0)

    const dateAchat = achat => {
        if (!achat.date_achat) return null

        const date = new Date(achat.date_achat)

        if (isNaN(date.getTime())) return null

        date.setHours(0, 0, 0, 0)
        return date
    }

    if (filtrePeriode.value === 'aujourd_hui') {
        resultat = resultat.filter(achat => {
            const date = dateAchat(achat)
            return date && date.getTime() === maintenant.getTime()
        })
    }

    if (filtrePeriode.value === 'cette_semaine') {
        const debutSemaine = new Date(maintenant)
        const jour = debutSemaine.getDay()
        const decalage = jour === 0 ? 6 : jour - 1

        debutSemaine.setDate(debutSemaine.getDate() - decalage)

        resultat = resultat.filter(achat => {
            const date = dateAchat(achat)
            return date && date >= debutSemaine && date <= maintenant
        })
    }

    if (filtrePeriode.value === 'ce_mois') {
        resultat = resultat.filter(achat => {
            const date = dateAchat(achat)

            return date &&
                date.getMonth() === maintenant.getMonth() &&
                date.getFullYear() === maintenant.getFullYear()
        })
    }

    if (filtrePeriode.value === 'mois_precedent') {
        const debutMoisPrecedent = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth() - 1,
            1
        )

        const debutMoisActuel = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth(),
            1
        )

        resultat = resultat.filter(achat => {
            const date = dateAchat(achat)

            return date &&
                date >= debutMoisPrecedent &&
                date < debutMoisActuel
        })
    }

    if (filtrePeriode.value === 'cette_annee') {
        resultat = resultat.filter(achat => {
            const date = dateAchat(achat)

            return date &&
                date.getFullYear() === maintenant.getFullYear()
        })
    }

    if (filtrePeriode.value === 'personnalise') {
        resultat = resultat.filter(achat => {
            const date = dateAchat(achat)

            if (!date) return false

            if (dateDebut.value) {
                const debut = new Date(dateDebut.value)
                debut.setHours(0, 0, 0, 0)

                if (date < debut) return false
            }

            if (dateFin.value) {
                const fin = new Date(dateFin.value)
                fin.setHours(0, 0, 0, 0)

                if (date > fin) return false
            }

            return true
        })
    }

    // 3. Filtrage par statut de paiement
    if (filtreStatut.value !== 'tous') {
        resultat = resultat.filter(achat => {
            const paye = Number(achat.montant_paye || 0)
            const reste = Number(achat.reste_a_payer || 0)

            if (filtreStatut.value === 'payee') {
                return reste <= 0 && paye > 0
            }

            if (filtreStatut.value === 'partielle') {
                return paye > 0 && reste > 0
            }

            if (filtreStatut.value === 'impayee') {
                return paye <= 0
            }

            return true
        })
    }

    return resultat
})

// Statistiques des achats
const totalAchats = computed(() => {
    return achats.value.reduce(
        (total, achat) => total + Number(achat.montant_total || 0),
        0
    )
})

const achatsDuMois = computed(() => {
    const maintenant = new Date()

    return achats.value
        .filter(achat => {
            const date = new Date(achat.date_achat)

            return (
                date.getMonth() === maintenant.getMonth() &&
                date.getFullYear() === maintenant.getFullYear()
            )
        })
        .reduce(
            (total, achat) => total + Number(achat.montant_total || 0),
            0
        )
})

const totalPaye = computed(() => {
    return achats.value.reduce(
        (total, achat) => total + Number(achat.montant_paye || 0),
        0
    )
})

const totalResteAPayer = computed(() => {
    return achats.value.reduce(
        (total, achat) => total + Number(achat.reste_a_payer || 0),
        0
    )
})

const formaterMontant = (montant) => {
    return Number(montant).toLocaleString('fr-FR')
}


// Chargement
const chargement = ref(false)
const erreur = ref('')

// Formulaire
const fournisseurSelectionne = ref('')
const montantPaye = ref(0)
const modePaiement = ref('ESPECES')

// Lignes de l'achat
const lignesAchat = ref([])
// modification
const achatEnModification = ref(null)
const achatSelectionne = ref(null)
const afficherDetailsAchat = ref(false)


// Gestion des paiements d'achat
const paiementsAchat = ref([])
const chargementPaiements = ref(false)

const afficherFormulairePaiement = ref(false)

const nouveauPaiement = ref({
    montant: 0,
    mode_paiement: 'ESPECES',
    observation: ''
})

const erreurPaiement = ref('')


// Récupérer les données depuis Django
const chargerDonnees = async () => {
    chargement.value = true
    erreur.value = ''

    try {
        const [reponseFournisseurs, reponseArticles, reponseAchats] =
            await Promise.all([
                api.get('fournisseurs/'),
                api.get('articles/'),
                api.get('achats/')
            ])

        fournisseurs.value =
            reponseFournisseurs.data.results ?? reponseFournisseurs.data

        articles.value =
            (reponseArticles.data.results ?? reponseArticles.data)
                .filter(article => article.actif && !article.est_un_service)

        achats.value =
            reponseAchats.data.results ?? reponseAchats.data

    } catch (error) {
        console.error('Erreur de chargement :', error)

        erreur.value = "Impossible de charger les données."
    } finally {
        chargement.value = false
    }
}

// Ajouter une ligne d'article
const ajouterLigne = () => {
    lignesAchat.value.push({
        article: '',
        quantite: 1,
        prix_unitaire: 0
    })
}

// Supprimer une ligne d'article
const supprimerLigne = (index) => {
    lignesAchat.value.splice(index, 1)
}

// Calculer le montant total
const montantTotal = computed(() => {
    return lignesAchat.value.reduce((total, ligne) => {
        return total + (
            Number(ligne.quantite || 0) *
            Number(ligne.prix_unitaire || 0)
        )
    }, 0)
})

// Calculer le reste à payer
const resteAPayer = computed(() => {
    return montantTotal.value - Number(montantPaye.value || 0)
})

// Mettre à jour le prix lorsqu'un article est sélectionné
const changerArticle = (index) => {
    const ligne = lignesAchat.value[index]

    const articleSelectionne = articles.value.find(
        article => article.id === Number(ligne.article)
    )

    if (articleSelectionne) {
        ligne.prix_unitaire = Number(
            articleSelectionne.cout_achat_initial
        )
    } else {
        ligne.prix_unitaire = 0
    }
}

// Affichage des detail
async function ouvrirDetailsAchat(achat) {
    achatSelectionne.value = achat
    afficherDetailsAchat.value = true

    afficherFormulairePaiement.value = false
    paiementsAchat.value = []

    await chargerPaiementsAchat(achat.id)
}

function fermerDetailsAchat() {
    afficherDetailsAchat.value = false
    achatSelectionne.value = null
}

// Charger l'historique des paiements
const chargerPaiementsAchat = async (achatId) => {
    chargementPaiements.value = true
    erreurPaiement.value = ''

    try {
        const reponse = await api.get(
            `paiements-achats/?achat=${achatId}`
        )

        paiementsAchat.value =
            reponse.data.results ?? reponse.data

    } catch (error) {
        console.error('Erreur de chargement des paiements :', error)
        erreurPaiement.value = "Impossible de charger les paiements."
    } finally {
        chargementPaiements.value = false
    }
}

// Ouvrir le formulaire de paiement
const ouvrirFormulairePaiement = () => {
    nouveauPaiement.value = {
        montant: 0,
        mode_paiement: 'ESPECES',
        observation: ''
    }

    erreurPaiement.value = ''
    afficherFormulairePaiement.value = true
}

// Fermer le formulaire de paiement
const fermerFormulairePaiement = () => {
    afficherFormulairePaiement.value = false
    erreurPaiement.value = ''
}

// Enregistrer un paiement
const enregistrerPaiement = async () => {
    erreurPaiement.value = ''

    if (!achatSelectionne.value) return

    const montant = Number(nouveauPaiement.value.montant)

    if (montant <= 0) {
        erreurPaiement.value = 'Le montant doit être supérieur à zéro.'
        return
    }

    if (montant > Number(achatSelectionne.value.reste_a_payer)) {
        erreurPaiement.value = 'Le montant dépasse le reste à payer.'
        return
    }

    try {
        chargementPaiements.value = true

        await api.post('paiements-achats/', {
            achat: achatSelectionne.value.id,
            montant,
            mode_paiement: nouveauPaiement.value.mode_paiement,
            observation: nouveauPaiement.value.observation
        })

        afficherFormulairePaiement.value = false

        await chargerDonnees()

        achatSelectionne.value = achats.value.find(
            achat => achat.id === achatSelectionne.value.id
        )

        await chargerPaiementsAchat(achatSelectionne.value.id)
        notifier('Paiement enregistré avec succès.', 'success')

    } catch (error) {
        console.error('Erreur lors du paiement :', error)

        erreurPaiement.value =
            error.response?.data?.montant?.[0] ||
            error.response?.data?.detail ||
            "Impossible d'enregistrer le paiement."

    } finally {
        chargementPaiements.value = false
    }
}


// Ouvrir un achat pour le modifier
const ouvrirModification = (achat) => {
    achatEnModification.value = achat

    fournisseurSelectionne.value = achat.fournisseur
    montantPaye.value = Number(achat.montant_paye)
    modePaiement.value = achat.mode_paiement

    lignesAchat.value = achat.lignes.map(ligne => ({
        article: Number(ligne.article?.id ?? ligne.article),
        quantite: Number(ligne.quantite),
        prix_unitaire: Number(ligne.prix_unitaire)
    }))

    erreur.value = ''
    afficherFormulaire.value = true
}

// Fermer et réinitialiser le formulaire
const fermerFormulaire = () => {
    afficherFormulaire.value = false

    achatEnModification.value = null
    fournisseurSelectionne.value = ''
    montantPaye.value = 0
    modePaiement.value = 'ESPECES'
    lignesAchat.value = []
    erreur.value = ''
}


// Enregistrer un nouvel achat
const enregistrerAchat = async () => {
    erreur.value = ''
    const modificationEnCours = Boolean(achatEnModification.value)

    if (!fournisseurSelectionne.value) {
        erreur.value = 'Veuillez sélectionner un fournisseur.'
        return
    }

    if (lignesAchat.value.length === 0) {
        erreur.value = 'Veuillez ajouter au moins un article.'
        return
    }

    for (const ligne of lignesAchat.value) {
        if (
            !ligne.article ||
            ligne.quantite <= 0 ||
            ligne.prix_unitaire < 0
        ) {
            erreur.value = 'Veuillez vérifier les articles et les quantités.'
            return
        }
    }

    if (
        montantPaye.value < 0 ||
        montantPaye.value > montantTotal.value
    ) {
        erreur.value = 'Le montant payé est invalide.'
        return
    }

    const donnees = {
        fournisseur: Number(fournisseurSelectionne.value),
        montant_paye: Number(montantPaye.value),
        mode_paiement: modePaiement.value,
        lignes: lignesAchat.value.map(ligne => ({
            article: Number(ligne.article),
            quantite: Number(ligne.quantite),
            prix_unitaire: Number(ligne.prix_unitaire)
        }))
    }

    try {
        chargement.value = true

        if (achatEnModification.value) {
            // Modifier un achat existant
            await api.put(
                `achats/${achatEnModification.value.id}/`,
                donnees
            )
        } else {
            // Créer un nouvel achat
            await api.post('achats/', donnees)
        }

        // Réinitialiser le formulaire
        fournisseurSelectionne.value = ''
        montantPaye.value = 0
        modePaiement.value = 'ESPECES'
        lignesAchat.value = []
        achatEnModification.value = null

        afficherFormulaire.value = false

        await chargerDonnees()
        notifier(modificationEnCours ? 'Achat modifié avec succès.' : 'Achat enregistré avec succès.', 'success')

    } catch (error) {
        console.error('Erreur lors de l’enregistrement :', error)

        erreur.value =
            error.response?.data?.detail ||
            error.response?.data?.stock ||
            "Impossible d'enregistrer cet achat."

    } finally {
        chargement.value = false
    }
}


// La demande de suppression ouvre une confirmation accessible avant tout appel API.
const supprimerAchat = (achat) => {
    achatASupprimer.value = achat
    confirmationSuppression.value = true
}

const confirmerSuppressionAchat = async () => {
    const achat = achatASupprimer.value
    if (!achat) return

    try {
        suppressionEnCours.value = true
        chargement.value = true

        await api.delete(`achats/${achat.id}/`)

        confirmationSuppression.value = false
        achatASupprimer.value = null
        await chargerDonnees()
        notifier('Achat supprimé avec succès.', 'success')

    } catch (error) {
        console.error('Erreur lors de la suppression :', error)

        erreur.value =
            error.response?.data?.paiement ||
            error.response?.data?.stock ||
            error.response?.data?.detail ||
            "Impossible de supprimer cet achat."
        notifier(erreur.value, 'error')
    } finally {
        chargement.value = false
        suppressionEnCours.value = false
    }
}



// Charger les données à l'ouverture de la page
onMounted(() => {
    chargerDonnees()
})

</script>

<style scoped>
.transactions-page { display: grid; min-width: 0; gap: var(--gf-space-5); padding-bottom: var(--gf-space-8); }
.transaction-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--gf-space-4); }
.transaction-tabs { display: flex; flex-wrap: wrap; gap: var(--gf-space-2); }
.transaction-panel { display: grid; min-width: 0; gap: var(--gf-space-4); padding: clamp(1rem, 2vw, 1.5rem); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.summary-panel { max-width: 58rem; }
.panel-heading { display: flex; min-width: 0; align-items: center; justify-content: space-between; gap: var(--gf-space-3); }
.panel-heading h2, .section-eyebrow, .subsection-title, .muted-copy { margin: 0; }
.panel-heading h2 { color: var(--gf-color-ink); font-size: var(--gf-text-lg); }
.section-eyebrow { margin-bottom: var(--gf-space-1); color: var(--gf-color-brand-700); font-size: var(--gf-text-xs); font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
.subsection-title { color: var(--gf-color-ink); font-size: var(--gf-text-md); }
.muted-copy { margin-top: .25rem; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.summary-list, .financial-summary, .detail-grid { display: grid; gap: 0; margin: 0; }
.summary-list > div, .financial-summary > div { display: flex; min-width: 0; align-items: center; justify-content: space-between; gap: var(--gf-space-3); padding: .85rem 0; border-bottom: 1px solid var(--gf-color-border); }
.summary-list > div:last-child, .financial-summary > div:last-child { border-bottom: 0; }
.summary-list dt, .financial-summary dt, .detail-grid dt { color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.summary-list dd, .financial-summary dd, .detail-grid dd { margin: 0; color: var(--gf-color-ink); font-weight: 700; text-align: right; overflow-wrap: anywhere; }
.positive-value { color: var(--gf-color-success) !important; }
.warning-value { color: var(--gf-color-warning) !important; }
.date-filter { display: flex; min-width: 0; align-items: center; gap: .4rem; color: var(--gf-color-muted); font-size: var(--gf-text-xs); }
.date-filter input { min-width: 0; }
.table-link { padding: 0; border: 0; background: transparent; color: var(--gf-color-brand-700); font: inherit; font-weight: 700; text-align: left; text-decoration: underline; text-underline-offset: .15em; cursor: pointer; }
.row-actions { display: flex; flex-wrap: wrap; gap: .35rem; }
.detail-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--gf-space-3); }
.detail-grid > div { min-width: 0; padding: .9rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); background: #f8faf8; }
.detail-grid dd { margin-top: .35rem; text-align: left; }
.subsection-title + .line-list, .detail-grid + .subsection-title { margin-top: var(--gf-space-4); }
.line-list { display: grid; gap: .55rem; }
.line-item { display: flex; min-width: 0; align-items: center; justify-content: space-between; gap: var(--gf-space-3); padding: .8rem .9rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); background: #fff; }
.line-item > div { display: grid; min-width: 0; gap: .15rem; }
.line-item span, .line-item small { color: var(--gf-color-muted); font-size: var(--gf-text-xs); overflow-wrap: anywhere; }
.line-item > strong { flex: 0 0 auto; text-align: right; }
.financial-summary { margin-top: var(--gf-space-4); padding: .35rem 1rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); background: #f8faf8; }
.payment-heading { margin: var(--gf-space-5) 0 var(--gf-space-3); }
.payment-callout { display: flex; align-items: center; justify-content: space-between; gap: var(--gf-space-3); padding: 1rem; border: 1px solid #d6e8da; border-radius: var(--gf-radius-sm); background: var(--gf-color-brand-100); color: var(--gf-color-brand-800); }
.payment-callout strong { font-size: var(--gf-text-lg); text-align: right; }
.transaction-form { display: grid; min-width: 0; gap: var(--gf-space-4); }
.line-editor { display: grid; gap: var(--gf-space-3); }
.sale-line, .purchase-line { display: grid; min-width: 0; grid-template-columns: minmax(12rem, 2fr) minmax(6rem, .7fr) minmax(8rem, 1fr) auto; align-items: end; gap: var(--gf-space-3); padding: var(--gf-space-3); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); background: #fbfcfb; }
.purchase-line { grid-template-columns: minmax(12rem, 1.7fr) minmax(6rem, .65fr) minmax(8rem, 1fr) minmax(8rem, 1fr) auto; }
.line-total { display: grid; min-width: 0; gap: .25rem; padding: .55rem 0; }
.line-total span { color: var(--gf-color-muted); font-size: var(--gf-text-xs); }
.line-total strong { overflow-wrap: anywhere; }
.checkout-summary { grid-template-columns: repeat(2, minmax(0, 1fr)); align-items: end; gap: var(--gf-space-3); padding: var(--gf-space-4); }
.checkout-summary > div { min-height: 3.2rem; }
.checkout-summary dd { margin-top: .25rem; font-size: var(--gf-text-md); text-align: left; }
.inline-error { margin: 0; padding: .75rem .9rem; border-radius: var(--gf-radius-sm); background: #fcebea; color: var(--gf-color-danger); font-size: var(--gf-text-sm); }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; }
@media (max-width: 64rem) { .transaction-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } .purchase-line { grid-template-columns: repeat(2, minmax(0, 1fr)); } .purchase-line > :first-child { grid-column: 1 / -1; } }
@media (max-width: 48rem) { .transactions-page { gap: var(--gf-space-4); } .transaction-stats { gap: var(--gf-space-3); } .transaction-panel { gap: var(--gf-space-3); padding: var(--gf-space-3); } .panel-heading { align-items: flex-start; flex-direction: column; } .detail-grid { grid-template-columns: 1fr; } .sale-line, .purchase-line { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: var(--gf-space-3); } .sale-line > :first-child, .purchase-line > :first-child { grid-column: 1 / -1; } .line-total { min-height: 2.75rem; } .checkout-summary { grid-template-columns: 1fr; } .row-actions { justify-content: flex-end; } }
@media (max-width: 24rem) { .transaction-stats { grid-template-columns: 1fr; } .transaction-tabs > * { flex: 1 1 100%; } .payment-callout { align-items: flex-start; flex-direction: column; } .payment-callout strong { text-align: left; } }
</style>
