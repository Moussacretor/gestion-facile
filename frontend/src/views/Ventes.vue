<template>
  <main class="transactions-page">
    <PageHeader title="Ventes" eyebrow="Activité commerciale" description="Suivez les ventes, les encaissements et les créances clients.">
      <template #actions>
        <BaseBadge variant="neutral">FCFA</BaseBadge>
        <BaseButton icon="plus" size="lg" @click="ouvrirNouvelleVente">Nouvelle vente</BaseButton>
      </template>
    </PageHeader>

    <section class="transaction-stats" aria-label="Indicateurs des ventes">
      <StatCard title="Total des ventes" :value="formaterMontant(totalVentes)" icon="sales" :loading="chargement" />
      <StatCard title="Ventes du jour" :value="ventesDuJour" description="Nombre de ventes enregistrées" icon="calendar" :loading="chargement" />
      <StatCard title="Montant encaissé" :value="formaterMontant(totalEncaisse)" icon="check" tone="positive" :loading="chargement" />
      <StatCard title="Reste à encaisser" :value="formaterMontant(totalReste)" icon="wallet" tone="warning" :loading="chargement" />
    </section>

    <nav class="transaction-tabs" aria-label="Affichage des ventes">
      <BaseButton :variant="onglet === 'resume' ? 'primary' : 'secondary'" @click="onglet = 'resume'">Résumé</BaseButton>
      <BaseButton :variant="onglet === 'liste' ? 'primary' : 'secondary'" @click="onglet = 'liste'">Liste des ventes</BaseButton>
    </nav>

    <section v-if="onglet === 'liste'" class="transaction-panel">
      <SearchFilterBar v-model="recherche" placeholder="Rechercher par numéro ou client…" :loading="chargement" show-clear @clear="reinitialiserFiltresVentes">
        <template #filters>
          <label class="sr-only" for="vente-periode">Période</label>
          <select id="vente-periode" v-model="filtrePeriode">
            <option value="tous">Toutes les périodes</option><option value="aujourd_hui">Aujourd’hui</option><option value="cette_semaine">Cette semaine</option><option value="ce_mois">Ce mois</option><option value="mois_precedent">Mois précédent</option><option value="cette_annee">Cette année</option><option value="personnalise">Période personnalisée</option>
          </select>
          <label class="sr-only" for="vente-statut">Statut de paiement</label>
          <select id="vente-statut" v-model="filtreStatut">
            <option value="tous">Tous les statuts</option><option value="payee">Payée</option><option value="partiellement_payee">Partiellement payée</option><option value="impayee">Impayée</option>
          </select>
          <template v-if="filtrePeriode === 'personnalise'"><label class="date-filter">Du <input v-model="dateDebut" type="date"></label><label class="date-filter">Au <input v-model="dateFin" type="date"></label></template>
        </template>
      </SearchFilterBar>

      <StatePanel v-if="erreur" state="error" title="Chargement impossible" :message="erreur" @retry="chargerVentes" />
      <DataTable v-else :columns="colonnesVentes" :rows="ventesFiltrees" row-key="id" caption="Ventes correspondant aux filtres" :loading="chargement" empty-title="Aucune vente trouvée" empty-message="Essayez une autre recherche ou modifiez les filtres.">
        <template #cell-numero="{ row }"><button class="table-link" type="button" @click="ouvrirDetailsVente(row)">{{ row.numero }}</button></template>
        <template #cell-client_nom="{ row }">{{ row.client_nom || 'Client comptoir' }}</template>
        <template #cell-date_vente="{ row }">{{ formaterDate(row.date_vente) }}</template>
        <template #cell-montant_total="{ row }"><strong>{{ formaterMontant(row.montant_total) }}</strong></template>
        <template #cell-statut="{ row }"><BaseBadge :variant="row.statut === 'PAYEE' ? 'success' : row.statut === 'PARTIELLEMENT_PAYEE' ? 'warning' : 'danger'" dot>{{ libelleStatutVente(row.statut) }}</BaseBadge></template>
        <template #cell-actions="{ row }"><BaseButton size="sm" variant="secondary" @click="ouvrirDetailsVente(row)">Détails</BaseButton></template>
      </DataTable>
    </section>

    <section v-else class="transaction-panel summary-panel">
      <div class="panel-heading"><div><p class="section-eyebrow">Vue d’ensemble</p><h2>Résumé des ventes</h2></div><BaseBadge variant="info">{{ ventes.length }} vente(s)</BaseBadge></div>
      <dl class="summary-list"><div><dt>Nombre de ventes</dt><dd>{{ ventes.length }}</dd></div><div><dt>Chiffre d’affaires</dt><dd>{{ formaterMontant(totalVentes) }}</dd></div><div><dt>Total encaissé</dt><dd class="positive-value">{{ formaterMontant(totalEncaisse) }}</dd></div><div><dt>Créances clients</dt><dd class="warning-value">{{ formaterMontant(totalReste) }}</dd></div></dl>
      <StatePanel v-if="erreur" state="error" title="Chargement impossible" :message="erreur" @retry="chargerVentes" />
      <StatePanel v-else-if="!chargement && ventes.length === 0" state="empty" title="Aucune vente enregistrée" message="Les ventes apparaîtront ici après leur création." />
      <StatePanel v-else-if="chargement" state="loading" message="Chargement des ventes…" />
    </section>

    <BaseModal v-model:open="afficherDetailsVente" title="Détails de la vente" :description="venteSelectionnee?.numero || ''" size="lg">
      <template v-if="venteSelectionnee">
        <dl class="detail-grid"><div><dt>Client</dt><dd>{{ venteSelectionnee.client_nom || 'Client comptoir' }}</dd></div><div><dt>Date</dt><dd>{{ formaterDate(venteSelectionnee.date_vente) }}</dd></div><div><dt>Mode de paiement</dt><dd>{{ venteSelectionnee.mode_paiement }}</dd></div></dl>
        <h3 class="subsection-title">Articles vendus</h3>
        <div class="line-list"><div v-for="ligne in venteSelectionnee.lignes" :key="ligne.id" class="line-item"><div><strong>{{ ligne.article_nom }}</strong><span>{{ ligne.quantite }} unité(s)</span></div><strong>{{ formaterMontant(ligne.sous_total) }}</strong></div></div>
        <dl class="financial-summary"><div><dt>Montant total</dt><dd>{{ formaterMontant(venteSelectionnee.montant_total) }}</dd></div><div><dt>Montant payé</dt><dd class="positive-value">{{ formaterMontant(venteSelectionnee.montant_paye) }}</dd></div><div><dt>Reste à payer</dt><dd class="warning-value">{{ formaterMontant(venteSelectionnee.reste_a_payer) }}</dd></div></dl>
        <div class="panel-heading payment-heading"><h3 class="subsection-title">Historique des paiements</h3><BaseButton v-if="Number(venteSelectionnee.reste_a_payer) > 0" size="sm" @click="ouvrirFormulaireEncaissement">Ajouter un encaissement</BaseButton></div>
        <StatePanel v-if="!venteSelectionnee.paiements?.length" state="empty" title="Aucun paiement" message="Aucun encaissement n’est enregistré pour cette vente." />
        <div v-else class="line-list"><div v-for="paiement in venteSelectionnee.paiements" :key="paiement.id" class="line-item"><div><strong>{{ Number(paiement.montant).toLocaleString('fr-FR') }} FCFA</strong><span>{{ paiement.mode_paiement }} · {{ new Date(paiement.date_paiement || paiement.date).toLocaleString('fr-FR') }}</span><small v-if="paiement.observation">{{ paiement.observation }}</small></div></div></div>
      </template>
      <template #footer><BaseButton variant="secondary" @click="afficherDetailsVente = false">Fermer</BaseButton><BaseButton variant="secondary" @click="modifierVente(venteSelectionnee)">Modifier la vente</BaseButton><BaseButton icon="sales" @click="ouvrirFacture(venteSelectionnee.id)">Voir la facture PDF</BaseButton></template>
    </BaseModal>

    <BaseModal v-model:open="afficherFormulaireEncaissement" title="Nouvel encaissement" description="Enregistrer un paiement complet ou partiel." size="md">
      <form class="transaction-form" @submit.prevent="enregistrerEncaissement"><div class="payment-callout"><span>Reste à payer</span><strong>{{ formaterMontant(venteSelectionnee?.reste_a_payer || 0) }}</strong></div>
        <FormField label="Montant à encaisser (FCFA)" required><template #default="{ id, describedBy, invalid }"><input :id="id" v-model.number="montantEncaissement" type="number" min="1" :max="Number(venteSelectionnee?.reste_a_payer || 0)" required :aria-describedby="describedBy" :aria-invalid="invalid || undefined"></template></FormField>
        <FormField label="Mode de paiement" required><template #default="{ id, describedBy }"><select :id="id" v-model="modeEncaissement" required :aria-describedby="describedBy"><option value="ESPECES">Espèces</option><option value="BANQUE">Banque</option><option value="MOBILE_MONEY">Mobile Money</option></select></template></FormField>
        <FormField label="Observation" help="Facultative"><template #default="{ id }"><textarea :id="id" v-model="observationEncaissement" rows="3" placeholder="Ajouter une observation…"></textarea></template></FormField>
      </form>
      <template #footer><BaseButton variant="secondary" @click="fermerFormulaireEncaissement">Annuler</BaseButton><BaseButton :loading="encaissementEnCours" loading-label="Enregistrement…" @click="enregistrerEncaissement">Confirmer le paiement</BaseButton></template>
    </BaseModal>

    <BaseModal v-model:open="afficherFormulaire" :title="modeModification ? 'Modifier la vente' : 'Nouvelle vente'" description="Sélectionnez le client et les articles à enregistrer." size="xl">
      <div class="transaction-form"><FormField label="Client"><template #default="{ id }"><select :id="id" v-model="nouvelleVenteData.client"><option :value="null">Client comptoir</option><option v-for="client in clients" :key="client.id" :value="client.id">{{ client.nom }}</option></select></template></FormField>
        <div class="panel-heading"><div><h3 class="subsection-title">Articles</h3><p class="muted-copy">Choisissez un article et ajustez la quantité.</p></div><BaseButton size="sm" variant="secondary" icon="plus" @click="ajouterLigne">Ajouter un article</BaseButton></div>
        <div class="line-editor"><div v-for="(ligne, index) in nouvelleVenteData.lignes" :key="index" class="sale-line"><FormField label="Article" required><template #default="{ id }"><select :id="id" v-model="ligne.article" required><option value="">Choisir un article</option><option v-for="article in articles.filter(a => a.actif && !a.est_un_service)" :key="article.id" :value="article.id">{{ article.nom }} · {{ formaterMontant(article.prix_vente) }} · Stock {{ article.stock_disponible }}</option></select></template></FormField><FormField label="Quantité" required><template #default="{ id }"><input :id="id" v-model.number="ligne.quantite" type="number" min="1" required></template></FormField><div class="line-total"><span>Sous-total</span><strong>{{ formaterMontant((articles.find(a => a.id === Number(ligne.article))?.prix_vente || 0) * Number(ligne.quantite || 0)) }}</strong></div><BaseButton variant="ghost" size="sm" aria-label="Retirer cet article" @click="supprimerLigne(index)">Retirer</BaseButton></div></div>
        <div class="financial-summary checkout-summary"><div><dt>Montant total</dt><dd>{{ formaterMontant(montantTotalNouvelleVente) }}</dd></div><template v-if="!modeModification"><FormField label="Montant payé (FCFA)"><template #default="{ id }"><input :id="id" v-model.number="nouvelleVenteData.montant_paye" type="number" min="0" :max="montantTotalNouvelleVente" placeholder="0"></template></FormField><FormField label="Mode de paiement"><template #default="{ id }"><select :id="id" v-model="nouvelleVenteData.mode_paiement"><option value="ESPECES">Espèces</option><option value="BANQUE">Banque</option><option value="MOBILE_MONEY">Mobile Money</option></select></template></FormField><div><dt>Reste à payer</dt><dd class="warning-value">{{ formaterMontant(Math.max(0, montantTotalNouvelleVente - Number(nouvelleVenteData.montant_paye || 0))) }}</dd></div></template></div>
      </div>
      <template #footer><BaseButton variant="secondary" @click="afficherFormulaire = false">Annuler</BaseButton><BaseButton @click="enregistrerVente">{{ modeModification ? 'Enregistrer les modifications' : 'Enregistrer la vente' }}</BaseButton></template>
    </BaseModal>
    <Toast :show="notification.show" :message="notification.message" :variant="notification.variant" @dismiss="notification.show = false" />
  </main>
</template>

<script setup>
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
import Toast from '../components/ui/Toast.vue'

defineOptions({ name: 'VueJournalVentes' })

// Données
const ventes = ref([])
const venteSelectionnee = ref(null)
const afficherDetailsVente = ref(false)

// Encaissement d'une vente
const afficherFormulaireEncaissement = ref(false)
const montantEncaissement = ref(0)
const modeEncaissement = ref('ESPECES')
const observationEncaissement = ref('')
const encaissementEnCours = ref(false)


const onglet = ref('resume')

const recherche = ref('')
const chargement = ref(false)
const erreur = ref('')
// Les notifications remplacent les alertes navigateur sans changer le traitement métier.
const notification = ref({ show: false, message: '', variant: 'info' })
const notifier = (message, variant = 'info') => {
    notification.value = { show: true, message: String(message), variant }
}

const colonnesVentes = [
    { key: 'numero', label: 'Vente' },
    { key: 'client_nom', label: 'Client' },
    { key: 'date_vente', label: 'Date' },
    { key: 'montant_total', label: 'Montant', align: 'right' },
    { key: 'statut', label: 'Paiement' },
    { key: 'actions', label: 'Actions', align: 'right' },
]

const libelleStatutVente = (statut) => ({
    PAYEE: 'Payée',
    PARTIELLEMENT_PAYEE: 'Partiellement payée',
    IMPAYEE: 'Impayée',
}[statut] || 'Non renseigné')

const reinitialiserFiltresVentes = () => {
    recherche.value = ''
    filtrePeriode.value = 'tous'
    filtreStatut.value = 'tous'
    dateDebut.value = ''
    dateFin.value = ''
}

// Filtres des ventes
const filtrePeriode = ref('tous')
const filtreStatut = ref('tous')

const dateDebut = ref('')
const dateFin = ref('')


const clients = ref([])
const articles = ref([])

const afficherFormulaire = ref(false)
// Gestion de la modification d'une vente
const venteEnModification = ref(null)

const modeModification = computed(() => {
    return venteEnModification.value !== null
})

const nouvelleVenteData = ref({
    client: null,
    montant_paye: 0,
    mode_paiement: 'ESPECES',
    lignes: [
        {
            article: '',
            quantite: 1
        }
    ]
})

const ajouterLigne = () => {
    nouvelleVenteData.value.lignes.push({
        article: '',
        quantite: 1
    })
}

const supprimerLigne = (index) => {
    if (nouvelleVenteData.value.lignes.length > 1) {
        nouvelleVenteData.value.lignes.splice(index, 1)
    }
}


const montantTotalNouvelleVente = computed(() => {
    return nouvelleVenteData.value.lignes.reduce((total, ligne) => {
        const article = articles.value.find(
            a => a.id === Number(ligne.article)
        )

        if (!article) return total

        return total + (
            Number(article.prix_vente) * Number(ligne.quantite || 0)
        )
    }, 0)
})

// fonction transmettra les données à Django
const enregistrerVente = async () => {
    try {
        // Vérifier les articles
        if (nouvelleVenteData.value.lignes.length === 0) {
            notifier('Ajoute au moins un article.')
            return
        }

        for (const ligne of nouvelleVenteData.value.lignes) {
            if (!ligne.article || Number(ligne.quantite) <= 0) {
                notifier('Vérifie les articles et les quantités.')
                return
            }

            const article = articles.value.find(
                a => a.id === Number(ligne.article)
            )

            if (!article) {
                notifier('Article introuvable.')
                return
            }

            // Récupérer l'ancienne quantité de cet article dans la vente
            const ancienneQuantite = venteEnModification.value
                ? venteEnModification.value.lignes
                    .filter(l => Number(l.article) === Number(ligne.article))
                    .reduce((total, l) => total + Number(l.quantite), 0)
                : 0

            // Stock réellement disponible pour cette opération
            const stockDisponible = Number(article.stock_disponible) + ancienneQuantite

            if (Number(ligne.quantite) > stockDisponible) {
                notifier(
                    `Stock insuffisant pour ${article.nom}. Stock disponible : ${stockDisponible}`
                )
                return
            }
        }


        //Cela évitera les erreurs lors de l'enregistrement.
        const articlesSelectionnes = nouvelleVenteData.value.lignes.map(
            ligne => Number(ligne.article)
        )

        if (new Set(articlesSelectionnes).size !== articlesSelectionnes.length) {
            notifier('Tu ne peux pas sélectionner deux fois le même article.')
            return
        }


        // Vérifier le montant payé uniquement lors d'une nouvelle vente
        const montantPaye = Number(nouvelleVenteData.value.montant_paye)

        if (
            !modeModification.value &&
            (
                montantPaye < 0 ||
                montantPaye > montantTotalNouvelleVente.value
            )
        ) {
            notifier('Le montant payé est incorrect.')
            return
        }

        // Préparer les données
        const donnees = {
            client: nouvelleVenteData.value.client,
            lignes: nouvelleVenteData.value.lignes.map(ligne => ({
                article: Number(ligne.article),
                quantite: Number(ligne.quantite)
            }))
        }

        // Mémoriser le mode avant la réinitialisation
        const modificationEnCours = modeModification.value

        // Création ou modification
        if (modificationEnCours) {

            await api.patch(
                `ventes/${venteEnModification.value.id}/`,
                donnees
            )

        } else {

            donnees.montant_paye = montantPaye
            donnees.mode_paiement = nouvelleVenteData.value.mode_paiement

            await api.post('ventes/', donnees)
        }

        // Message de confirmation
        notifier(
            modificationEnCours
                ? 'Vente modifiée avec succès !'
                : 'Vente enregistrée avec succès !',
            'success'
        )

        // Actualiser les ventes
        await chargerVentes()

        // Fermer le formulaire
        afficherFormulaire.value = false

        // Quitter le mode modification
        venteEnModification.value = null

        // Réinitialiser le formulaire
        nouvelleVenteData.value = {
            client: null,
            montant_paye: 0,
            mode_paiement: 'ESPECES',
            lignes: [
                {
                    article: '',
                    quantite: 1
                }
            ]
        }

    } catch (error) {
        console.error('Erreur lors de l’enregistrement :', error)

        const message = error.response?.data
            ? JSON.stringify(error.response.data)
            : 'Impossible d’enregistrer la vente.'

        notifier(message, 'error')
    }
}


// Formater les montants en FCFA
const formaterMontant = (montant) => {
    return Number(montant || 0).toLocaleString('fr-FR') + ' FCFA'
}

// Formater les dates
const formaterDate = (date) => {
    if (!date) return ''

    return new Date(date).toLocaleDateString('fr-FR')
}

// Charger les ventes depuis Django
const chargerVentes = async () => {
    chargement.value = true
    erreur.value = ''

    try {
        const reponse = await api.get('ventes/')
        ventes.value = reponse.data

    } catch (error) {
        console.error(error)
        erreur.value = 'Impossible de charger les ventes.'
    } finally {
        chargement.value = false
    }
}

// Cette fonction permettra de sélectionner une vente et de récupérer toutes ses informations pour les afficher dans une fenêtre.
const ouvrirDetailsVente = (vente) => {
    venteSelectionnee.value = vente
    afficherDetailsVente.value = true
}

// Préparer la modification d'une vente
const modifierVente = (vente) => {
    venteEnModification.value = vente

    nouvelleVenteData.value = {
        client: vente.client,
        montant_paye: 0,
        mode_paiement: vente.mode_paiement || 'ESPECES',
        lignes: vente.lignes.map(ligne => ({
            article: ligne.article,
            quantite: ligne.quantite
        }))
    }

    afficherDetailsVente.value = false
    afficherFormulaire.value = true
}


// Ouvrir un formulaire pour une nouvelle vente
const ouvrirNouvelleVente = () => {
    venteEnModification.value = null

    nouvelleVenteData.value = {
        client: null,
        montant_paye: 0,
        mode_paiement: 'ESPECES',
        lignes: [
            {
                article: '',
                quantite: 1
            }
        ]
    }

    afficherFormulaire.value = true
}


// Préparer le formulaire d'encaissement
const ouvrirFormulaireEncaissement = () => {
    montantEncaissement.value = Number(
        venteSelectionnee.value?.reste_a_payer || 0
    )

    modeEncaissement.value = 'ESPECES'
    observationEncaissement.value = ''

    afficherFormulaireEncaissement.value = true
}

const fermerFormulaireEncaissement = () => {
    afficherFormulaireEncaissement.value = false
}

// Enregistrer un encaissement
const enregistrerEncaissement = async () => {
    const montant = Number(montantEncaissement.value)
    const reste = Number(venteSelectionnee.value?.reste_a_payer || 0)

    if (montant <= 0) {
        notifier('Veuillez saisir un montant valide.')
        return
    }

    if (montant > reste) {
        notifier('Le montant dépasse le reste à payer.')
        return
    }

    encaissementEnCours.value = true

    const venteId = venteSelectionnee.value.id

    try {
        await api.post(`ventes/${venteId}/paiement/`, {
            montant: montant,
            mode_paiement: modeEncaissement.value,
            observation: observationEncaissement.value
        })

        // Actualiser la liste des ventes
        await chargerVentes()

        // Actualiser les détails de la vente sélectionnée
        const venteActualisee = ventes.value.find(
            vente => vente.id === venteId
        )

        if (venteActualisee) {
            venteSelectionnee.value = venteActualisee
        }

        afficherFormulaireEncaissement.value = false

        notifier('Encaissement enregistré avec succès !', 'success')

    } catch (error) {
        console.error(error)

        const message =
            error.response?.data?.detail ||
            "Une erreur est survenue lors de l'encaissement."

        notifier(message, 'error')

    } finally {
        encaissementEnCours.value = false
    }
}

// Ouvrir la facture PDF
function ouvrirFacture(venteId) {
    const url = `${api.defaults.baseURL}ventes/${venteId}/facture/`

    window.open(url, '_blank')
}



//Charger les clients depuis Django
const chargerClients = async () => {
    try {
        const reponse = await api.get('clients/')
        clients.value = reponse.data
    } catch (error) {
        console.error('Erreur lors du chargement des clients :', error)
    }
}


//Charger les articles depuis Django
const chargerArticles = async () => {
    try {
        const reponse = await api.get('articles/')
        articles.value = reponse.data
    } catch (error) {
        console.error('Erreur lors du chargement des articles :', error)
    }
}


// Total des ventes
const totalVentes = computed(() => {
    return ventes.value.reduce(
        (total, vente) => total + Number(vente.montant_total || 0),
        0
    )
})

// Total encaissé
const totalEncaisse = computed(() => {
    return ventes.value.reduce(
        (total, vente) => total + Number(vente.montant_paye || 0),
        0
    )
})

// Reste à encaisser
const totalReste = computed(() => {
    return ventes.value.reduce(
        (total, vente) => total + Number(vente.reste_a_payer || 0),
        0
    )
})

// Nombre de ventes du jour
const ventesDuJour = computed(() => {
    const aujourdHui = new Date().toLocaleDateString('en-CA')

    return ventes.value.filter(vente => {
        return vente.date_vente?.startsWith(aujourdHui)
    }).length
})

// Recherche et filtres des ventes
const ventesFiltrees = computed(() => {
    const terme = recherche.value.toLowerCase().trim()

    const maintenant = new Date()

    let debut = null
    let fin = null

    // Déterminer la période
    if (filtrePeriode.value === 'aujourd_hui') {
        debut = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth(),
            maintenant.getDate()
        )

        fin = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth(),
            maintenant.getDate() + 1
        )

    } else if (filtrePeriode.value === 'cette_semaine') {
        const jour = maintenant.getDay()
        const difference = jour === 0 ? 6 : jour - 1

        debut = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth(),
            maintenant.getDate() - difference
        )

        fin = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth(),
            maintenant.getDate() + 1
        )

    } else if (filtrePeriode.value === 'ce_mois') {
        debut = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth(),
            1
        )

        fin = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth(),
            maintenant.getDate() + 1
        )

    } else if (filtrePeriode.value === 'mois_precedent') {
        debut = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth() - 1,
            1
        )

        fin = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth(),
            1
        )

    } else if (filtrePeriode.value === 'cette_annee') {
        debut = new Date(
            maintenant.getFullYear(),
            0,
            1
        )

        fin = new Date(
            maintenant.getFullYear(),
            maintenant.getMonth(),
            maintenant.getDate() + 1
        )

    } else if (filtrePeriode.value === 'personnalise') {
        if (dateDebut.value) {
            debut = new Date(dateDebut.value + 'T00:00:00')
        }

        if (dateFin.value) {
            fin = new Date(dateFin.value + 'T23:59:59')
        }
    }

    return ventes.value.filter(vente => {
        // Recherche par numéro ou nom du client
        const numero = vente.numero?.toLowerCase() || ''
        const client = vente.client_nom?.toLowerCase() || 'client comptant'

        const correspondRecherche =
            numero.includes(terme) ||
            client.includes(terme)

        // Filtrer par période
        const dateVente = new Date(vente.date_vente)

        const correspondDate =
            (!debut || dateVente >= debut) &&
            (!fin || dateVente < fin)

        // Filtrer par statut
        let correspondStatut = true

        if (filtreStatut.value === 'payee') {
            correspondStatut = vente.statut === 'PAYEE'

        } else if (filtreStatut.value === 'partiellement_payee') {
            correspondStatut = vente.statut === 'PARTIELLEMENT_PAYEE'

        } else if (filtreStatut.value === 'impayee') {
            correspondStatut = vente.statut === 'IMPAYEE'
        }

        return (
            correspondRecherche &&
            correspondDate &&
            correspondStatut
        )
    })
})

// Chargement initial
onMounted(() => {
    chargerVentes()
    chargerClients()
    chargerArticles()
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
