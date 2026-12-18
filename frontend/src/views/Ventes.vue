<template>
    <div class="page-ventes">

        <!-- En-tête -->
        <header class="entete">
            <div>
                <h1>Journal des ventes</h1>
                <p>Suivi des ventes et des encaissements</p>
            </div>

            <span class="badge">FCFA</span>
        </header>

        <!-- Statistiques -->
        <section class="statistiques">

            <div class="carte-stat">
                <span>Total des ventes</span>
                <h2>{{ formaterMontant(totalVentes) }}</h2>
            </div>

            <div class="carte-stat">
                <span>Ventes du jour</span>
                <h2>{{ ventesDuJour }}</h2>
            </div>

            <div class="carte-stat">
                <span>Montant encaissé</span>
                <h2>{{ formaterMontant(totalEncaisse) }}</h2>
            </div>

            <div class="carte-stat">
                <span>Reste à encaisser</span>
                <h2 class="orange">{{ formaterMontant(totalReste) }}</h2>
            </div>

        </section>

        <!-- Navigation Liste / Résumé -->
        <div class="onglets">


            <button :class="{ actif: onglet === 'resume' }" @click="onglet = 'resume'">
                Résumé
            </button>

            <button :class="{ actif: onglet === 'liste' }" @click="onglet = 'liste'">
                Liste
            </button>

        </div>

        <!-- Liste des ventes -->
        <section v-if="onglet === 'liste'" class="section-ventes">

            <div class="conteneur-recherche">
                <span class="icone-recherche">⌕</span>

                <input v-model="recherche" type="text" placeholder="Rechercher une vente..." class="recherche">

                <button v-if="recherche" class="effacer-recherche" @click="recherche = ''" type="button">
                    ×
                </button>
            </div>



            <!-- Filtres des ventes -->
            <div class="filtres-ventes">

                <!-- Filtre par période -->
                <select v-model="filtrePeriode" class="select-filtre">
                    <option value="tous">Toutes les périodes</option>
                    <option value="aujourd_hui">Aujourd'hui</option>
                    <option value="cette_semaine">Cette semaine</option>
                    <option value="ce_mois">Ce mois</option>
                    <option value="mois_precedent">Mois précédent</option>
                    <option value="cette_annee">Cette année</option>
                    <option value="personnalise">Période personnalisée</option>
                </select>

                <!-- Filtre par statut -->
                <select v-model="filtreStatut" class="select-filtre">
                    <option value="tous">Tous les statuts</option>
                    <option value="payee">Payée</option>
                    <option value="partiellement_payee">Partiellement payée</option>
                    <option value="impayee">Impayée</option>
                </select>

                <!-- Dates personnalisées -->
                <div v-if="filtrePeriode === 'personnalise'" class="dates-personnalisees">
                    <label>
                        Du :
                        <input type="date" v-model="dateDebut" class="input-date-filtre">
                    </label>

                    <label>
                        Au :
                        <input type="date" v-model="dateFin" class="input-date-filtre">
                    </label>
                </div>

                <!-- Réinitialiser les filtres -->
                <button type="button" class="btn-reinitialiser-filtres" @click="
                    filtrePeriode = 'tous';
                filtreStatut = 'tous';
                dateDebut = '';
                dateFin = '';
                recherche = ''
                    ">
                    Réinitialiser
                </button>

            </div>


            <div v-if="chargement" class="message">
                Chargement des ventes...
            </div>

            <div v-else-if="erreur" class="message erreur">
                {{ erreur }}
            </div>

            <div v-else-if="ventesFiltrees.length === 0" class="message">
                Aucune vente enregistrée pour le moment.
            </div>


            <!-- // Rend une vente cliquable -->
            <div v-if="ventesFiltrees.length > 0" v-for="vente in ventesFiltrees" :key="vente.id" class="carte-vente"
                @click="ouvrirDetailsVente(vente)">

                <div class="ligne-vente">
                    <strong>{{ vente.numero }}</strong>

                    <strong>
                        {{ formaterMontant(vente.montant_total) }}
                    </strong>
                </div>

                <div class="ligne-secondaire">
                    <span>
                        {{ vente.client_nom || 'Client comptant' }}
                    </span>

                    <span>{{ formaterDate(vente.date_vente) }}</span>
                </div>

                <div class="ligne-vente bas-vente">
                    <span class="statut" :class="{
                        'paye': vente.statut === 'PAYEE',
                        'partiel': vente.statut === 'PARTIELLEMENT_PAYEE',
                        'impaye': vente.statut === 'IMPAYEE'
                    }">
                        {{
                            vente.statut === 'PAYEE'
                                ? 'Payée'
                                : vente.statut === 'PARTIELLEMENT_PAYEE'
                                    ? 'Partiellement payée'
                                    : 'Impayée'
                        }}
                    </span>

                    <small>
                        Reste : {{ formaterMontant(vente.reste_a_payer) }}
                    </small>
                </div>

            </div>

            <div v-if="ventesFiltrees.length === 0" class="aucune-vente">
                <span class="icone-vide">🔎</span>
                <h3>Aucune vente trouvée</h3>
                <p>Essaie avec un autre numéro de vente ou un autre nom de client.</p>
            </div>

        </section>

        <!-- Résumé -->
        <section v-else class="section-ventes">

            <h3>Résumé des ventes</h3>

            <div class="resume-ligne">
                <span>Nombre de ventes</span>
                <strong>{{ ventes.length }}</strong>
            </div>

            <div class="resume-ligne">
                <span>Chiffre d'affaires</span>
                <strong>{{ formaterMontant(totalVentes) }}</strong>
            </div>

            <div class="resume-ligne">
                <span>Total encaissé</span>
                <strong class="vert">
                    {{ formaterMontant(totalEncaisse) }}
                </strong>
            </div>

            <div class="resume-ligne">
                <span>Créances clients</span>
                <strong class="orange">
                    {{ formaterMontant(totalReste) }}
                </strong>
            </div>

        </section>


        <!-- Affichage des detaille de vente -->
        <!-- Fenêtre des détails de vente -->
        <div v-if="afficherDetailsVente" class="fond-modal">

            <div class="modal-vente">

                <div class="entete-modal">
                    <h2>Détails de la vente</h2>

                    <button @click="afficherDetailsVente = false">
                        ×
                    </button>
                </div>

                <div v-if="venteSelectionnee" class="contenu-modal details-vente">

                    <!-- Informations générales -->
                    <div class="infos-vente">

                        <div class="info-vente">
                            <span>Numéro de facture</span>
                            <strong>{{ venteSelectionnee.numero }}</strong>
                        </div>

                        <div class="info-vente">
                            <span>Client</span>
                            <strong>{{ venteSelectionnee.client_nom || 'Client comptoir' }}</strong>
                        </div>

                        <div class="info-vente">
                            <span>Date de vente</span>
                            <strong>{{ formaterDate(venteSelectionnee.date_vente) }}</strong>
                        </div>

                        <div class="info-vente">
                            <span>Mode de paiement</span>
                            <strong>{{ venteSelectionnee.mode_paiement }}</strong>
                        </div>

                    </div>

                    <!-- Articles vendus -->
                    <h3>Articles vendus</h3>

                    <div v-for="ligne in venteSelectionnee.lignes" :key="ligne.id" class="article-detail">
                        <span>
                            {{ ligne.article_nom }} × {{ ligne.quantite }}
                        </span>

                        <strong>{{ formaterMontant(ligne.sous_total) }}</strong>
                    </div>

                    <!-- Récapitulatif financier -->
                    <div class="resume-financier">

                        <div class="resume-ligne">
                            <span>Montant total</span>
                            <strong>{{ formaterMontant(venteSelectionnee.montant_total) }}</strong>
                        </div>

                        <div class="resume-ligne">
                            <span>Montant payé</span>
                            <strong class="vert">
                                {{ formaterMontant(venteSelectionnee.montant_paye) }}
                            </strong>
                        </div>

                        <div class="resume-ligne total-final">
                            <span>Reste à payer</span>
                            <strong class="orange">
                                {{ formaterMontant(venteSelectionnee.reste_a_payer) }}
                            </strong>
                        </div>

                    </div>

                    <!-- Historique des encaissements -->
                    <div class="historique-paiements">

                        <div class="paiements-entete">
                            <h3>Historique des paiements</h3>

                            <button v-if="Number(venteSelectionnee.reste_a_payer) > 0" class="btn-ajouter-paiement"
                                @click="ouvrirFormulaireEncaissement">
                                + Ajouter un encaissement💰
                            </button>
                        </div>

                        <p v-if="!venteSelectionnee.paiements || venteSelectionnee.paiements.length === 0"
                            class="message-vide">
                            Aucun paiement enregistré pour cette vente.
                        </p>

                        <div v-else class="liste-paiements">

                            <div v-for="paiement in venteSelectionnee.paiements" :key="paiement.id"
                                class="carte-paiement">
                                <div>
                                    <strong>
                                        {{ Number(paiement.montant).toLocaleString('fr-FR') }} FCFA
                                    </strong>

                                    <span>{{ paiement.mode_paiement }}</span>
                                </div>

                                <div>
                                    <span>
                                        {{ new Date(paiement.date_paiement || paiement.date).toLocaleString('fr-FR') }}
                                    </span>

                                    <small v-if="paiement.observation">
                                        {{ paiement.observation }}
                                    </small>
                                </div>
                            </div>

                        </div>

                    </div>

                    <!-- Bouton facture PDF -->


                    <div class="actions-facture">

                        <button class="bouton-facture" @click="modifierVente(venteSelectionnee)">
                            ✏️ Modifier la vente
                        </button>

                        <button class="bouton-facture" @click="ouvrirFacture(venteSelectionnee.id)">
                            📄 Voir la facture PDF
                        </button>

                    </div>


                </div>

            </div>

        </div>

        <!-- Fenêtre modale d'encaissement -->
        <Transition name="historique">
            <div v-if="afficherFormulaireEncaissement" class="fond-modal" @click.self="fermerFormulaireEncaissement">
                <div class="modal-vente formulaire-paiement-modal">

                    <div class="entete-modal">
                        <h2>Nouvel encaissement</h2>

                        <button class="btn-fermer" @click="fermerFormulaireEncaissement">
                            ×
                        </button>
                    </div>

                    <form @submit.prevent="enregistrerEncaissement">

                        <div class="contenu-modal">

                            <div class="resume-paiement">
                                <span>Reste à payer</span>

                                <strong>
                                    {{ Number(venteSelectionnee?.reste_a_payer || 0).toLocaleString('fr-FR') }}
                                    FCFA
                                </strong>
                            </div>

                            <div class="champ-formulaire">
                                <label>Montant à encaisser (FCFA)</label>

                                <input type="number" v-model.number="montantEncaissement" min="1" required>
                            </div>

                            <div class="champ-formulaire">
                                <label>Mode de paiement</label>

                                <select v-model="modeEncaissement" required>
                                    <option value="ESPECES">Espèces</option>
                                    <option value="BANQUE">Banque</option>
                                    <option value="MOBILE_MONEY">Mobile Money</option>
                                </select>
                            </div>

                            <div class="champ-formulaire">
                                <label>Observation (facultative)</label>

                                <textarea v-model="observationEncaissement" rows="3"
                                    placeholder="Ajouter une observation..."></textarea>
                            </div>

                        </div>

                        <div class="details-actions">
                            <button type="button" class="btn-annuler" @click="fermerFormulaireEncaissement">
                                Annuler
                            </button>

                            <button type="submit" class="btn-confirmer" :disabled="encaissementEnCours">
                                {{ encaissementEnCours ? 'Enregistrement...' : 'Confirmer le paiement' }}
                            </button>
                        </div>

                    </form>

                </div>
            </div>
        </Transition>


        <!-- Bouton nouvelle vente -->
        <button class="bouton-ajouter" @click="ouvrirNouvelleVente">
            +
        </button>

        <!-- Formulaire nouvelle vente -->
        <div v-if="afficherFormulaire" class="fond-modal">

            <div class="modal-vente">

                <div class="entete-modal">
                    <h2>{{ modeModification ? 'Modifier la vente' : 'Nouvelle vente' }}</h2>

                    <button @click="afficherFormulaire = false">
                        ×
                    </button>
                </div>

                <div class="contenu-modal">

                    <label>Client</label>

                    <select v-model="nouvelleVenteData.client">
                        <option :value="null">Client comptoir</option>

                        <option v-for="client in clients" :key="client.id" :value="client.id">
                            {{ client.nom }}
                        </option>
                    </select>

                    <h3>Articles</h3>

                    <button type="button" class="bouton-ajouter-ligne" @click="ajouterLigne">
                        + Ajouter un article
                    </button>


                    <div v-for="(ligne, index) in nouvelleVenteData.lignes" :key="index" class="ligne-formulaire">

                        <select v-model="ligne.article">
                            <option value="">Choisir un article</option>

                            <option v-for="article in articles.filter(a => a.actif && !a.est_un_service)"
                                :key="article.id" :value="article.id">
                                {{ article.nom }} - {{ article.prix_vente }} FCFA
                                (Stock : {{ article.stock_disponible }})
                            </option>
                        </select>

                        <input type="number" v-model.number="ligne.quantite" min="1" placeholder="Quantité">

                        <div class="sous-total-ligne">
                            {{
                                formaterMontant(
                                    (articles.find(a => a.id === Number(ligne.article))?.prix_vente || 0)
                                    * Number(ligne.quantite || 0)
                                )
                            }}
                        </div>

                        <button type="button" class="bouton-supprimer-ligne" @click="supprimerLigne(index)">
                            ×
                        </button>

                    </div>


                    <div class="total-vente">
                        <span>Montant total :</span>
                        <strong>{{ formaterMontant(montantTotalNouvelleVente) }}</strong>
                    </div>

                    <!-- Cela permettra de saisir le montant reçu, de choisir le mode de paiement et de voir automatiquement le reste à payer -->

                    <div class="paiement-vente" v-if="!modeModification">

                        <label>Montant payé (FCFA)</label>

                        <input type="number" v-model.number="nouvelleVenteData.montant_paye" min="0"
                            :max="montantTotalNouvelleVente" placeholder="Montant versé">

                        <label>Mode de paiement</label>

                        <select v-model="nouvelleVenteData.mode_paiement">
                            <option value="ESPECES">Espèces</option>
                            <option value="BANQUE">Banque</option>
                            <option value="MOBILE_MONEY">Mobile Money</option>
                        </select>

                        <div class="reste-vente">
                            <span>Reste à payer :</span>
                            <strong>
                                {{ formaterMontant(
                                    Math.max(0, montantTotalNouvelleVente - Number(nouvelleVenteData.montant_paye || 0))
                                ) }}
                            </strong>
                        </div>

                    </div>

                    <div class="actions-vente">

                        <button type="button" class="bouton-annuler" @click="afficherFormulaire = false">
                            Annuler
                        </button>

                        <button type="button" class="bouton-enregistrer" @click="enregistrerVente">
                            {{ modeModification ? 'Enregistrer les modifications' : 'Enregistrer la vente' }}
                        </button>

                    </div>

                </div>

            </div>

        </div>

    </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../services/api'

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
            alert('Ajoute au moins un article.')
            return
        }

        for (const ligne of nouvelleVenteData.value.lignes) {
            if (!ligne.article || Number(ligne.quantite) <= 0) {
                alert('Vérifie les articles et les quantités.')
                return
            }

            const article = articles.value.find(
                a => a.id === Number(ligne.article)
            )

            if (!article) {
                alert('Article introuvable.')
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
                alert(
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
            alert('Tu ne peux pas sélectionner deux fois le même article.')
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
            alert('Le montant payé est incorrect.')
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
        alert(
            modificationEnCours
                ? 'Vente modifiée avec succès !'
                : 'Vente enregistrée avec succès !'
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

        alert(message)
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
        alert('Veuillez saisir un montant valide.')
        return
    }

    if (montant > reste) {
        alert('Le montant dépasse le reste à payer.')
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

        alert('Encaissement enregistré avec succès !')

    } catch (error) {
        console.error(error)

        const message =
            error.response?.data?.detail ||
            "Une erreur est survenue lors de l'encaissement."

        alert(message)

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

// Préparer la prochaine étape
const nouvelleVente = () => {
    alert('Le formulaire de nouvelle vente sera ajouté à la prochaine étape.')
}

// Chargement initial
onMounted(() => {
    chargerVentes()
    chargerClients()
    chargerArticles()
})
</script>

<style scoped>
/*boutons Annuler et Enregistrer la vente. */
.actions-vente {
    display: flex;
    gap: 12px;
    margin-top: 20px;
}

.actions-vente button {
    flex: 1;
    padding: 13px;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    cursor: pointer;
    font-size: 14px;
}

.bouton-annuler {
    background: #f1f5f9;
    color: #334155;
}

.bouton-enregistrer {
    background: #0f9488;
    color: white;
}

.bouton-enregistrer:hover {
    background: #0d766e;
}


/*distinguer clairement le montant payé et le reste à payer. */
.paiement-vente {
    margin-top: 20px;
}

.paiement-vente label {
    display: block;
    font-weight: 600;
    margin-bottom: 8px;
}

.paiement-vente input,
.paiement-vente select {
    width: 100%;
    padding: 12px;
    border: 1px solid #ddd;
    border-radius: 8px;
    margin-bottom: 15px;
    box-sizing: border-box;
}

.reste-vente {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #fff7ed;
    padding: 15px;
    border-radius: 10px;
    margin-top: 10px;
}

.reste-vente strong {
    color: #ea580c;
    font-size: 18px;
}

/* style de  pour les vente */
.total-vente {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #f0fdfa;
    padding: 16px;
    border-radius: 10px;
    margin-top: 15px;
    border: 1px solid #99f6e4;
}

.total-vente span {
    font-weight: 600;
    color: #334155;
}

.total-vente strong {
    font-size: 20px;
    color: #0f9488;
}


.page-ventes {
    padding: 18px;
    padding-bottom: 100px;
    max-width: 750px;
    margin: auto;
}

.entete {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 22px;
    margin-top: 60px;
}

.entete h1 {
    font-size: 23px;
    margin: 0;
    color: #0f172a;
}

.entete p {
    color: #64748b;
    font-size: 13px;
    margin-top: 5px;
}

.badge {
    background: #0f9488;
    color: white;
    padding: 7px 12px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: bold;
}

.statistiques {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
    margin-bottom: 20px;
}

.carte-stat {
    background: white;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 15px;
}

.carte-stat span {
    color: #64748b;
    font-size: 12px;
}

.carte-stat h2 {
    font-size: 17px;
    margin: 9px 0 0;
    color: #0f172a;
}

.orange {
    color: #d97706 !important;
}

.vert {
    color: #15803d;
}

.onglets {
    display: flex;
    background: #e4e9f2;
    padding: 4px;
    border-radius: 12px;
    margin-bottom: 15px;
}

.onglets button {
    flex: 1;
    border: none;
    padding: 11px;
    border-radius: 9px;
    background: transparent;
    color: #64748b;
    font-weight: bold;
    cursor: pointer;
}

.onglets button.actif {
    background: #0f9488;
    color: white;
}

.section-ventes {
    background: white;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 15px;
}

.recherche {
    width: 100%;
    padding: 12px;
    border: 1px solid #d6dce8;
    border-radius: 10px;
    margin-bottom: 12px;
    outline: none;
}

.carte-vente {
    padding: 14px 0;
    border-bottom: 1px solid #e5e7eb;
}

.ligne-vente {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    align-items: center;
    color: #0f172a;
    font-size: 14px;
}

.ligne-secondaire {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    color: #64748b;
    font-size: 12px;
    margin-top: 9px;
}

.bas-vente {
    margin-top: 10px;
}

.statut {
    font-size: 11px;
    padding: 5px 9px;
    border-radius: 15px;
    font-weight: bold;
}

/* Vente entièrement payée */
.paye {
    background: #dcfce7;
    color: #15803d;
    border: 1px solid #86efac;
}

/* Vente partiellement payée */
.partiel {
    background: #ffedd5;
    color: #c2410c;
    border: 1px solid #fdba74;
}

/* Vente impayée */
.impaye {
    background: #fee2e2;
    color: #b91c1c;
    border: 1px solid #fca5a5;
}


/* Animation des badges de paiement */
.statut {
    display: inline-block;
    font-size: 11px;
    padding: 6px 10px;
    border-radius: 20px;
    font-weight: bold;
    transition: transform 0.25s ease, box-shadow 0.25s ease;
    cursor: default;
}

.statut:hover {
    transform: scale(1.08);
    box-shadow: 0 3px 8px rgba(0, 0, 0, 0.12);
}


.bas-vente small {
    color: #64748b;
}

.message {
    text-align: center;
    color: #64748b;
    padding: 25px 5px;
    font-size: 14px;
}

.erreur {
    color: #dc2626;
}

.resume-ligne {
    display: flex;
    justify-content: space-between;
    padding: 15px 0;
    border-bottom: 1px solid #e5e7eb;
    font-size: 14px;
}

.bouton-ajouter {
    position: fixed;
    bottom: 95px;
    right: 22px;
    width: 55px;
    height: 55px;
    border: none;
    border-radius: 50%;
    background: #04ca5a;
    color: white;
    font-size: 30px;
    cursor: pointer;
    box-shadow: 0 5px 15px #0f948855;
}

/* Fond du formulaire */
.fond-modal {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.55);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 15px;
    z-index: 1000;
}

/* Fenêtre du formulaire */
.modal-vente {
    background: white;
    width: 100%;
    max-width: 550px;
    max-height: 90vh;
    overflow-y: auto;
    border-radius: 15px;
    padding: 20px;
}

/* En-tête */
.entete-modal {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
}

.entete-modal h2 {
    margin: 0;
    font-size: 22px;
}

.entete-modal button {
    border: none;
    background: #f1f5f9;
    font-size: 25px;
    width: 35px;
    height: 35px;
    border-radius: 8px;
    cursor: pointer;
}

/* Contenu */
.contenu-modal label {
    display: block;
    font-weight: 600;
    margin-bottom: 8px;
}

.contenu-modal select,
.contenu-modal input {
    width: 100%;
    padding: 12px;
    border: 1px solid #ddd;
    border-radius: 8px;
    margin-bottom: 15px;
    font-size: 15px;
    box-sizing: border-box;
}

.contenu-modal h3 {
    margin-top: 15px;
    margin-bottom: 12px;
}


.ligne-formulaire {
    display: grid;
    grid-template-columns: 2fr 1fr 1fr 40px;
    gap: 8px;
    align-items: center;
}

.sous-total-ligne {
    font-size: 13px;
    font-weight: 600;
    color: #0f9488;
    text-align: right;
    padding-bottom: 15px;
}

.bouton-supprimer-ligne {
    height: 42px;
    border: none;
    border-radius: 8px;
    background: #fee2e2;
    color: #dc2626;
    font-size: 24px;
    cursor: pointer;
}


.bouton-supprimer-ligne {
    height: 42px;
    border: none;
    border-radius: 8px;
    background: #fee2e2;
    color: #dc2626;
    font-size: 24px;
    cursor: pointer;
}

.bouton-supprimer-ligne:hover {
    background: #fecaca;
}

@media (max-width: 400px) {
    .page-ventes {
        padding: 12px;
        padding-bottom: 100px;
    }

    .carte-stat {
        padding: 12px;
    }

    .carte-stat h2 {
        font-size: 15px;
    }
}


@media (max-width: 600px) {
    .modal-vente {
        padding: 15px;
    }

    .ligne-formulaire {
        grid-template-columns: 1fr 75px 1fr 35px;
        gap: 5px;
    }

    .ligne-formulaire select,
    .ligne-formulaire input {
        font-size: 12px;
        padding: 9px 5px;
    }

    .sous-total-ligne {
        font-size: 11px;
    }

    .bouton-supprimer-ligne {
        height: 36px;
        font-size: 20px;
    }

    .actions-vente button {
        font-size: 12px;
        padding: 12px 5px;
    }
}


/* Détails de la vente */
.details-vente {
    color: #334155;
}

.infos-vente {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-bottom: 25px;
}

.info-vente {
    background: #f8fafc;
    padding: 14px;
    border-radius: 10px;
    border: 1px solid #e2e8f0;
}

.info-vente span {
    display: block;
    color: #64748b;
    font-size: 12px;
    margin-bottom: 6px;
}

.info-vente strong {
    font-size: 14px;
    color: #1e293b;
}

.details-vente h3 {
    font-size: 16px;
    margin-bottom: 15px;
    color: #0f172a;
}

.article-detail {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    padding: 13px 0;
    border-bottom: 1px solid #e2e8f0;
}

.article-detail span {
    font-size: 14px;
}

.article-detail strong {
    font-size: 14px;
    white-space: nowrap;
}

.resume-financier {
    background: #f8fafc;
    padding: 15px;
    border-radius: 12px;
    margin-top: 20px;
}

.resume-financier .resume-ligne {
    padding: 10px 0;
    border-bottom: 1px solid #e2e8f0;
}

.resume-financier .resume-ligne:last-child {
    border-bottom: none;
}

.details-vente .total-final {
    background: #ccfbf1;
    padding: 15px;
    border-radius: 10px;
    margin-top: 15px;
}

.details-vente .total-final strong {
    color: #0f766e;
    font-size: 20px;
}

.details-vente .vert {
    color: #16a34a;
}

.details-vente .orange {
    color: #ea580c;
}

@media (max-width: 400px) {
    .infos-vente {
        grid-template-columns: 1fr;
    }

    .article-detail span,
    .article-detail strong {
        font-size: 12px;
    }
}


/* Bordures des cartes de ventes */
.carte-vente {
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    background: #ffffff;
}

/* Bordure au survol */
.carte-vente:hover {
    border-color: #0b3431;
}

/* Animation des cartes de vente */
.carte-vente {
    cursor: pointer;
    transition: transform 0.25s ease, box-shadow 0.25s ease;
}

.carte-vente:hover {
    transform: translateY(-10px);
    box-shadow: 0 8px 20px rgba(15, 154, 112, 0.12);
}

/* Animation du bouton ajouter */
.bouton-ajouter {
    transition: transform 0.25s ease, box-shadow 0.25s ease;
}

.bouton-ajouter:hover {
    transform: scale(1.12) rotate(5deg);
    box-shadow: 0 8px 18px rgba(15, 148, 136, 0.3);
}

.bouton-ajouter:active {
    transform: scale(0.92);
}

/* Respecter les préférences de réduction des animations */
@media (prefers-reduced-motion: reduce) {

    .carte-vente,
    .bouton-ajouter {
        transition: none;
    }
}


/* Animation des cartes statistiques (ventes total,vente du jour,montant encaisser et reste a encaisser )*/
.carte-stat {
    cursor: pointer;
    transition: transform 0.3s ease,
        box-shadow 0.3s ease,
        border-color 0.3s ease;
    border: 1px solid #e2e8f0;
}

.carte-stat:hover {
    transform: translateY(-5px);
    box-shadow: 0 8px 20px rgba(15, 148, 136, 0.12);
    border-color: #0f9488;
}

/* Effet au clic */
.carte-stat:active {
    transform: scale(0.98);
}

@media (prefers-reduced-motion: reduce) {
    .carte-stat {
        transition: none;
    }
}


/* Conteneur de recherche */
.conteneur-recherche {
    display: flex;
    align-items: center;
    gap: 10px;
    background: #ffffff;
    border: 1px solid #d6dce8;
    border-radius: 12px;
    padding: 0 12px;
    margin-bottom: 15px;
    transition: all 0.3s ease;
}

/* Effet au clic */
.conteneur-recherche:focus-within {
    border-color: #0f9488;
    box-shadow: 0 0 0 4px rgba(15, 148, 136, 0.12);
}

/* Icône */
.icone-recherche {
    font-size: 25px;
    color: #64748b;
}

/* Champ de recherche */
.conteneur-recherche .recherche {
    flex: 1;
    width: 100%;
    border: none;
    outline: none;
    margin: 0;
    padding: 13px 0;
    background: transparent;
    font-size: 14px;
}

/* Bouton effacer */
.effacer-recherche {
    border: none;
    background: #f1f5f9;
    color: #64748b;
    border-radius: 50%;
    width: 25px;
    height: 25px;
    font-size: 19px;
    cursor: pointer;
    transition: all 0.2s ease;
}

.effacer-recherche:hover {
    background: #fee2e2;
    color: #dc2626;
    transform: rotate(90deg);
}


/* Message lorsqu'aucune vente n'est trouvée */
.aucune-vente {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 40px 20px;
    margin-top: 15px;
    background: #f8fafc;
    border: 1px dashed #cbd5e1;
    border-radius: 14px;
}

.icone-vide {
    font-size: 38px;
    margin-bottom: 12px;
}

.aucune-vente h3 {
    color: #1e293b;
    font-size: 16px;
    margin-bottom: 8px;
}

.aucune-vente p {
    color: #64748b;
    font-size: 13px;
    max-width: 280px;
    line-height: 1.5;
}

/* Conteneur du bouton facture */
.actions-facture {
    margin-top: 20px;
    display: flex;
    justify-content: flex-end;
}

/* Bouton facture PDF */
.bouton-facture {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 12px 20px;
    background: #0b3431;
    color: white;
    border: none;
    border-radius: 10px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.25s ease;
}

.bouton-facture:hover {
    background: #0f766e;
    transform: translateY(-3px);
    box-shadow: 0 5px 14px rgba(15, 118, 110, 0.25);
}

.bouton-facture:active {
    transform: scale(0.97);
}


/* Filtres des ventes */
.filtres-ventes {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin: 18px 0 22px;
    padding: 16px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
}

/* Sélecteurs */
.select-filtre {
    min-width: 180px;
    padding: 11px 14px;
    background: white;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    color: #334155;
    font-size: 14px;
    outline: none;
    cursor: pointer;
    transition: border-color 0.2s ease,
        box-shadow 0.2s ease;
}

.select-filtre:focus {
    border-color: #0d9488;
    box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.12);
}

/* Dates personnalisées */
.dates-personnalisees {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
}

.dates-personnalisees label {
    display: flex;
    align-items: center;
    gap: 8px;
    color: #475569;
    font-size: 13px;
    font-weight: 500;
}

.input-date-filtre {
    padding: 10px;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    background: white;
    color: #334155;
    font-size: 13px;
    outline: none;
}

.input-date-filtre:focus {
    border-color: #0d9488;
}

/* Bouton réinitialiser */
.btn-reinitialiser-filtres {
    padding: 11px 16px;
    background: white;
    color: #64748b;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s ease;
}

.btn-reinitialiser-filtres:hover {
    background: #f1f5f9;
    color: #334155;
    border-color: #94a3b8;
}

/* Adaptation mobile */
@media (max-width: 768px) {
    .filtres-ventes {
        flex-direction: column;
        align-items: stretch;
    }

    .select-filtre {
        width: 100%;
        min-width: 0;
    }

    .dates-personnalisees {
        flex-direction: column;
        align-items: stretch;
    }

    .dates-personnalisees label {
        flex-direction: column;
        align-items: flex-start;
    }

    .input-date-filtre {
        width: 100%;
        box-sizing: border-box;
    }

    .btn-reinitialiser-filtres {
        width: 100%;
    }
}





/* 11 */
/* Historique des paiements */
.historique-paiements {
    margin-top: 25px;
    padding: 20px;
    background: #fff;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
}

.paiements-entete {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 18px;
}

.paiements-entete h3 {
    margin: 0;
    font-size: 17px;
    color: #1f2937;
}

.btn-ajouter-paiement {
    padding: 9px 15px;
    background: #0f9488;
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.2s ease, transform 0.2s ease;
}

.btn-ajouter-paiement:hover {
    background: #0d766e;
    transform: translateY(-2px);
}

.liste-paiements {
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.carte-paiement {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
    padding: 14px;
    background: #f9fafb;
    border: 1px solid #e5e7eb;
    border-radius: 9px;
}

.carte-paiement strong {
    display: block;
    color: #0f9488;
    margin-bottom: 5px;
}

.carte-paiement span,
.carte-paiement small {
    display: block;
    color: #6b7280;
    font-size: 13px;
}

.message-vide {
    color: #6b7280;
    font-size: 14px;
    text-align: center;
    padding: 15px;
}

/* Adaptation mobile */
@media (max-width: 600px) {

    .paiements-entete,
    .carte-paiement {
        align-items: flex-start;
        flex-direction: column;
    }
}

/* Animation réservée aux ordinateurs */
@media (hover: hover) and (pointer: fine) {
    .carte-paiement {
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    .carte-paiement:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
    }
}








/* 12 */
/* Fenêtre modale d'encaissement */
.formulaire-paiement-modal {
    max-width: 500px;
    width: 95%;
}

.resume-paiement {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 15px;
    margin-bottom: 20px;
    background: #f0fdfa;
    border: 1px solid #99f6e4;
    border-radius: 10px;
}

.resume-paiement span {
    color: #374151;
    font-weight: 500;
}

.resume-paiement strong {
    color: #0f9488;
    font-size: 18px;
}

.champ-formulaire {
    display: flex;
    flex-direction: column;
    gap: 7px;
    margin-bottom: 17px;
}

.champ-formulaire label {
    font-weight: 600;
    color: #374151;
    font-size: 14px;
}

.champ-formulaire input,
.champ-formulaire select,
.champ-formulaire textarea {
    width: 100%;
    padding: 11px;
    border: 1px solid #d1d5db;
    border-radius: 8px;
    font-size: 14px;
    outline: none;
    box-sizing: border-box;
}

.champ-formulaire input:focus,
.champ-formulaire select:focus,
.champ-formulaire textarea:focus {
    border-color: #0f9488;
    box-shadow: 0 0 0 3px rgba(15, 148, 136, 0.1);
}

.details-actions {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
    padding: 15px 20px;
    border-top: 1px solid #e5e7eb;
}

.btn-annuler,
.btn-confirmer {
    padding: 11px 16px;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    cursor: pointer;
}

.btn-annuler {
    background: #f3f4f6;
    color: #374151;
}

.btn-confirmer {
    background: #0f9488;
    color: white;
}

.btn-confirmer:hover {
    background: #0d766e;
}

.btn-confirmer:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

/* Animation sur ordinateur */
@media (hover: hover) and (pointer: fine) {

    .btn-confirmer,
    .btn-annuler {
        transition: 0.2s ease;
    }

    .btn-confirmer:hover,
    .btn-annuler:hover {
        transform: translateY(-2px);
    }
}
</style>