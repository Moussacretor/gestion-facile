<template>
    <div class="page-achats">

        <!-- En-tête -->
        <header class="entete">
            <div>
                <h1>Gestion des achats</h1>
                <p>Suivi des achats et des dépenses</p>
            </div>

            <span class="badge">FCFA</span>
        </header>

        <!-- Statistiques -->
        <!-- Statistiques -->
        <section class="statistiques">

            <div class="carte-stat">
                <span>Total des achats</span>
                <h2>{{ formaterMontant(totalAchats) }} FCFA</h2>
            </div>

            <div class="carte-stat">
                <span>Achats du mois</span>
                <h2>{{ formaterMontant(achatsDuMois) }} FCFA</h2>
            </div>

            <div class="carte-stat">
                <span>Montant payé</span>
                <h2>{{ formaterMontant(totalPaye) }} FCFA</h2>
            </div>

            <div class="carte-stat">
                <span>Reste à payer</span>
                <h2>{{ formaterMontant(totalResteAPayer) }} FCFA</h2>
            </div>

        </section>

        <!-- Actions -->
        <section class="actions">

            <button class="btn-liste-achats"
                @click="afficherListeAchats = !afficherListeAchats; afficherHistorique = false">
                {{ afficherListeAchats ? 'Masquer la liste' : 'Liste des achats' }}
            </button>

            <button class="btn-historique"
                @click="afficherHistorique = !afficherHistorique; afficherListeAchats = false">
                {{ afficherHistorique ? 'Masquer l’historique' : 'Historique' }}
            </button>

        </section>

        <!-- Recherche et filtres -->
        <section class="filtres-achats">

            <input type="text" v-model="rechercheAchat" placeholder="Rechercher par numéro ou fournisseur..."
                class="champ-recherche-achat">

            <select v-model="filtrePeriode" class="select-filtre-achat">
                <option value="tous">Toutes les périodes</option>
                <option value="aujourd_hui">Aujourd'hui</option>
                <option value="cette_semaine">Cette semaine</option>
                <option value="ce_mois">Ce mois-ci</option>
                <option value="mois_precedent">Mois précédent</option>
                <option value="cette_annee">Cette année</option>
                <option value="personnalise">Période personnalisée</option>
            </select>

            <select v-model="filtreStatut" class="select-filtre-achat">
                <option value="tous">Tous les statuts</option>
                <option value="payee">Payée</option>
                <option value="partielle">Partiellement payée</option>
                <option value="impayee">Impayée</option>
            </select>

            <template v-if="filtrePeriode === 'personnalise'">
                <label>
                    Du :
                    <input type="date" v-model="dateDebut" class="champ-date-achat">
                </label>

                <label>
                    Au :
                    <input type="date" v-model="dateFin" class="champ-date-achat">
                </label>
            </template>

            <button type="button" class="btn-reinitialiser-filtres" @click="
                rechercheAchat = '';
            filtrePeriode = 'tous';
            filtreStatut = 'tous';
            dateDebut = '';
            dateFin = ''
                ">
                Réinitialiser
            </button>

        </section>

        <!-- Message d'erreur général -->
        <p v-if="erreur" class="message-erreur">
            {{ erreur }}
        </p>

        <!-- affichage de la liste -->

        <Transition name="historique">
            <section v-if="afficherListeAchats" class="liste-achats">

                <h2>Liste des achats</h2>
                <p v-if="achatsFiltres.length === 0" class="message-vide">
                    Aucun achat ne correspond à votre recherche ou aux filtres.
                </p>

                <div v-else class="cartes-achats">

                    <article v-for="achat in achatsFiltres" :key="achat.id" class="carte-achat">
                        <div class="carte-achat-entete">
                            <div>
                                <h3>{{ achat.fournisseur_nom }}</h3>
                                <span>{{ achat.numero }}</span>
                            </div>

                            <span class="badge-statut" :class="{
                                'statut-payee': Number(achat.reste_a_payer) <= 0,
                                'statut-partielle': Number(achat.montant_paye) > 0 && Number(achat.reste_a_payer) > 0,
                                'statut-impayee': Number(achat.montant_paye) <= 0 && Number(achat.reste_a_payer) > 0
                            }">
                                {{
                                    Number(achat.reste_a_payer) <= 0 ? 'Payée' : Number(achat.montant_paye) > 0
                                        ? 'Partiellement payée'
                                        : 'Impayée'
                                }}
                            </span>
                        </div>

                        <div class="carte-achat-infos">
                            <span>
                                Date :
                                {{ new Date(achat.date_achat).toLocaleDateString('fr-FR') }}
                            </span>

                            <span>
                                {{ achat.lignes?.length || 0 }} article(s)
                            </span>
                        </div>

                        <div class="carte-achat-resume">

                            <div>
                                <span>Montant total</span>
                                <strong>
                                    {{ Number(achat.montant_total || 0).toLocaleString('fr-FR') }} FCFA
                                </strong>
                            </div>

                            <div>
                                <span>Montant payé</span>
                                <strong>
                                    {{ Number(achat.montant_paye || 0).toLocaleString('fr-FR') }} FCFA
                                </strong>
                            </div>

                            <div>
                                <span>Reste à payer</span>
                                <strong>
                                    {{ Number(achat.reste_a_payer || 0).toLocaleString('fr-FR') }} FCFA
                                </strong>
                            </div>

                        </div>

                        <div class="carte-achat-actions">

                            <button class="btn-details-achat" @click="ouvrirDetailsAchat(achat)">
                                Voir les détails
                            </button>

                            <button @click="ouvrirModification(achat)">
                                Modifier
                            </button>

                            <button @click="supprimerAchat(achat)">
                                Supprimer
                            </button>

                        </div>
                    </article>

                </div>

            </section>
        </Transition>


        <Transition name="historique">
            <div v-if="afficherDetailsAchat && achatSelectionne" class="details-overlay"
                @click.self="fermerDetailsAchat">

                <div class="details-modal">

                    <div class="details-entete">
                        <div>
                            <h2>Détails de l'achat</h2>
                            <p>{{ achatSelectionne.numero }}</p>
                        </div>

                        <button class="btn-fermer-details" @click="fermerDetailsAchat">
                            ×
                        </button>
                    </div>

                    <div class="details-contenu">

                        <h3>Informations générales</h3>

                        <div class="details-informations">
                            <div>
                                <span>Fournisseur</span>
                                <strong>{{ achatSelectionne.fournisseur_nom }}</strong>
                            </div>

                            <div>
                                <span>Date d'achat</span>
                                <strong>
                                    {{ new Date(achatSelectionne.date_achat).toLocaleDateString('fr-FR') }}
                                </strong>
                            </div>

                            <div>
                                <span>Numéro d'achat</span>
                                <strong>{{ achatSelectionne.numero }}</strong>
                            </div>
                        </div>

                        <h3>Articles achetés</h3>

                        <div class="details-table-container">
                            <table class="details-table">
                                <thead>
                                    <tr>
                                        <th>Article</th>
                                        <th>Quantité</th>
                                        <th>Prix unitaire</th>
                                        <th>Total</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr v-for="ligne in achatSelectionne.lignes" :key="ligne.id">
                                        <td>
                                            {{ ligne.article_nom || ligne.article?.nom || 'Article' }}
                                        </td>

                                        <td>{{ ligne.quantite }}</td>

                                        <td>
                                            {{ Number(ligne.prix_unitaire).toLocaleString('fr-FR') }} FCFA
                                        </td>

                                        <td>
                                            {{
                                                (Number(ligne.quantite) * Number(ligne.prix_unitaire))
                                                    .toLocaleString('fr-FR')
                                            }} FCFA
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                        <h3>Résumé financier</h3>

                        <div class="details-financier">
                            <div>
                                <span>Montant total</span>
                                <strong>
                                    {{ Number(achatSelectionne.montant_total).toLocaleString('fr-FR') }} FCFA
                                </strong>
                            </div>

                            <div>
                                <span>Montant payé</span>
                                <strong class="details-paye">
                                    {{ Number(achatSelectionne.montant_paye).toLocaleString('fr-FR') }} FCFA
                                </strong>
                            </div>

                            <div>
                                <span>Reste à payer</span>
                                <strong class="details-reste">
                                    {{ Number(achatSelectionne.reste_a_payer).toLocaleString('fr-FR') }} FCFA
                                </strong>
                            </div>
                        </div>

                        <!-- Historique des paiements -->
                        <div class="historique-paiements">

                            <div class="paiements-entete">
                                <h3>Historique des paiements</h3>

                                <button v-if="Number(achatSelectionne.reste_a_payer) > 0" class="btn-ajouter-paiement"
                                    @click="ouvrirFormulairePaiement">
                                    + Ajouter un paiement
                                </button>
                            </div>

                            <p v-if="chargementPaiements">
                                Chargement des paiements...
                            </p>

                            <p v-else-if="erreurPaiement" class="erreur">
                                {{ erreurPaiement }}
                            </p>

                            <p v-else-if="paiementsAchat.length === 0" class="message-vide">
                                Aucun paiement enregistré pour cet achat.
                            </p>

                            <div v-else class="liste-paiements">

                                <div v-for="paiement in paiementsAchat" :key="paiement.id" class="carte-paiement">
                                    <div>
                                        <strong>
                                            {{ Number(paiement.montant).toLocaleString('fr-FR') }} FCFA
                                        </strong>

                                        <span>
                                            {{ paiement.mode_paiement }}
                                        </span>
                                    </div>

                                    <div>
                                        <span>
                                            {{ new Date(paiement.date_paiement).toLocaleString('fr-FR') }}
                                        </span>

                                        <small v-if="paiement.observation">
                                            {{ paiement.observation }}
                                        </small>
                                    </div>
                                </div>

                            </div>

                        </div>

                    </div>

                    <div class="details-pied">
                        <button @click="fermerDetailsAchat">
                            Fermer
                        </button>
                    </div>

                </div>

            </div>
        </Transition>

        <!-- Fenêtre d'enregistrement d'un paiement -->
        <Transition name="historique">
            <div v-if="afficherFormulairePaiement && achatSelectionne" class="details-overlay"
                @click.self="fermerFormulairePaiement">
                <div class="details-modal formulaire-paiement-modal">

                    <div class="details-entete">
                        <div>
                            <h2>Enregistrer un paiement</h2>
                            <p>{{ achatSelectionne.numero }}</p>
                        </div>

                        <button class="btn-fermer-details" @click="fermerFormulairePaiement">
                            ×
                        </button>
                    </div>

                    <div class="details-contenu">

                        <div class="resume-paiement">
                            <span>Reste à payer</span>

                            <strong>
                                {{ Number(achatSelectionne.reste_a_payer).toLocaleString('fr-FR') }}
                                FCFA
                            </strong>
                        </div>

                        <form @submit.prevent="enregistrerPaiement">

                            <div class="champ-paiement">
                                <label>Montant du paiement (FCFA)</label>

                                <input type="number" v-model.number="nouveauPaiement.montant" min="1"
                                    :max="Number(achatSelectionne.reste_a_payer)" required
                                    placeholder="Exemple : 25000">
                            </div>

                            <div class="champ-paiement">
                                <label>Mode de paiement</label>

                                <select v-model="nouveauPaiement.mode_paiement">
                                    <option value="ESPECES">Espèces</option>
                                    <option value="BANQUE">Banque</option>
                                    <option value="MOBILE_MONEY">Mobile Money</option>
                                </select>
                            </div>

                            <div class="champ-paiement">
                                <label>Observation (facultatif)</label>

                                <textarea v-model="nouveauPaiement.observation" rows="3"
                                    placeholder="Ajouter une remarque..."></textarea>
                            </div>

                            <p v-if="erreurPaiement" class="erreur">
                                {{ erreurPaiement }}
                            </p>

                            <div class="details-pied">
                                <button type="button" class="btn-annuler-paiement" @click="fermerFormulairePaiement">
                                    Annuler
                                </button>

                                <button type="submit" :disabled="chargementPaiements">
                                    {{ chargementPaiements ? 'Enregistrement...' : 'Enregistrer le paiement' }}
                                </button>
                            </div>

                        </form>

                    </div>
                </div>
            </div>
        </Transition>



        <!-- Historique des achats -->


        <Transition name="historique">
            <section v-if="afficherHistorique" class="historique">

                <h2>Historique des achats</h2>

                <!-- Message si aucun achat -->
                <p v-if="achats.length === 0" class="message-vide">
                    Aucun achat à afficher pour le moment.
                </p>

                <!-- Tableau des achats -->
                <div v-else class="tableau-responsive">
                    <table class="tableau-achats">
                        <thead>
                            <tr>
                                <th>N° Achat</th>
                                <th>Fournisseur</th>
                                <th>Date</th>
                                <th>Montant total</th>
                                <th>Payé</th>
                                <th>Reste à payer</th>
                                <th>Statut</th>

                            </tr>
                        </thead>

                        <tbody>
                            <tr v-for="achat in achatsFiltres" :key="achat.id">
                                <td>{{ achat.numero }}</td>

                                <td>{{ achat.fournisseur_nom }}</td>

                                <td>
                                    {{ new Date(achat.date_achat).toLocaleDateString('fr-FR') }}
                                </td>

                                <td>
                                    {{ Number(achat.montant_total).toLocaleString('fr-FR') }} FCFA
                                </td>

                                <td>
                                    {{ Number(achat.montant_paye).toLocaleString('fr-FR') }} FCFA
                                </td>

                                <td>
                                    {{ Number(achat.reste_a_payer).toLocaleString('fr-FR') }} FCFA
                                </td>

                                <td>
                                    <span class="badge-statut" :class="{
                                        'statut-payee': achat.statut === 'PAYEE',
                                        'statut-partielle': achat.statut === 'PARTIELLEMENT_PAYEE',
                                        'statut-impayee': achat.statut === 'IMPAYEE'
                                    }">
                                        {{
                                            achat.statut === 'PAYEE'
                                                ? 'Payée'
                                                : achat.statut === 'PARTIELLEMENT_PAYEE'
                                                    ? 'Partiellement payée'
                                                    : 'Impayée'
                                        }}
                                    </span>
                                </td>



                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>
        </Transition>


        <!-- Fenêtre d'enregistrement d'un achat -->
        <Transition name="modal">
            <div v-if="afficherFormulaire" class="modal-overlay" @click.self="fermerFormulaire">
                <div class="modal-contenu">

                    <div class="modal-entete">
                        <div>
                            <h2>
                                {{ achatEnModification ? "Modifier l'achat" : "Nouvel achat" }}
                            </h2>
                            <p>Enregistrer une nouvelle opération d'achat</p>
                        </div>

                        <button class="btn-fermer" @click="fermerFormulaire">
                            ×
                        </button>
                    </div>

                    <div class="modal-corps">

                        <form @submit.prevent="enregistrerAchat">

                            <!-- Fournisseur -->
                            <div class="champ-formulaire">
                                <label>Fournisseur</label>

                                <select v-model.number="fournisseurSelectionne" required>
                                    <option value="" disabled>
                                        Sélectionner un fournisseur
                                    </option>

                                    <option v-for="fournisseur in fournisseurs" :key="fournisseur.id"
                                        :value="fournisseur.id">
                                        {{ fournisseur.nom }}
                                    </option>
                                </select>
                            </div>

                            <!-- Articles -->
                            <div class="section-articles">

                                <div class="titre-section">
                                    <h3>Articles achetés</h3>

                                    <button type="button" class="btn-ajouter-ligne" @click="ajouterLigne">
                                        + Ajouter un article
                                    </button>
                                </div>

                                <div v-for="(ligne, index) in lignesAchat" :key="index" class="ligne-achat">

                                    <div class="champ-formulaire">
                                        <label>Article</label>

                                        <select v-model.number="ligne.article" @change="changerArticle(index)" required>
                                            <option value="" disabled>
                                                Sélectionner un article
                                            </option>

                                            <option v-for="article in articles" :key="article.id" :value="article.id">
                                                {{ article.nom }}
                                            </option>
                                        </select>
                                    </div>

                                    <div class="champs-ligne">

                                        <div class="champ-formulaire">
                                            <label>Quantité</label>

                                            <input type="number" v-model.number="ligne.quantite" min="1" required>
                                        </div>

                                        <div class="champ-formulaire">
                                            <label>Prix unitaire (FCFA)</label>

                                            <input type="number" v-model.number="ligne.prix_unitaire" min="0" required>
                                        </div>

                                    </div>

                                    <div class="sous-total-ligne">
                                        <span>Sous-total :</span>

                                        <strong>
                                            {{ (ligne.quantite * ligne.prix_unitaire).toLocaleString('fr-FR') }} FCFA
                                        </strong>

                                        <button type="button" class="btn-supprimer-ligne"
                                            @click="supprimerLigne(index)">
                                            Supprimer
                                        </button>
                                    </div>

                                </div>

                                <p v-if="lignesAchat.length === 0" class="message-vide">
                                    Aucun article ajouté.
                                </p>

                            </div>

                            <!-- Montants -->
                            <div class="resume-achat">

                                <div>
                                    <span>Montant total</span>
                                    <strong>{{ montantTotal.toLocaleString('fr-FR') }} FCFA</strong>
                                </div>

                                <div class="champ-formulaire">
                                    <label>Montant payé (FCFA)</label>

                                    <input type="number" v-model.number="montantPaye" min="0" :max="montantTotal">
                                </div>

                                <div>
                                    <span>Reste à payer</span>
                                    <strong>{{ resteAPayer.toLocaleString('fr-FR') }} FCFA</strong>
                                </div>

                            </div>

                            <!-- Mode de paiement -->
                            <div class="champ-formulaire">
                                <label>Mode de paiement</label>

                                <select v-model="modePaiement">
                                    <option value="ESPECES">Espèces</option>
                                    <option value="BANQUE">Banque</option>
                                    <option value="MOBILE_MONEY">Mobile Money</option>
                                </select>
                            </div>

                            <!-- Message d'erreur -->
                            <p v-if="erreur" class="message-erreur">
                                {{ erreur }}
                            </p>

                            <!-- Actions -->
                            <div class="actions-formulaire">

                                <button type="button" class="btn-annuler" @click="fermerFormulaire">
                                    Annuler
                                </button>

                                <button type="submit" class="btn-enregistrer" :disabled="chargement">
                                    {{
                                        chargement
                                            ? 'Enregistrement...'
                                            : achatEnModification
                                                ? 'Enregistrer les modifications'
                                                : 'Enregistrer l’achat'
                                    }}
                                </button>
                            </div>

                        </form>

                    </div>

                </div>
            </div>
        </Transition>



        <!-- Bouton ajouter -->
        <button class="btn-ajouter" @click="afficherFormulaire = true">
            +
        </button>
    </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../services/api'

const afficherHistorique = ref(false)
const afficherListeAchats = ref(false)
const afficherFormulaire = ref(false)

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


// Supprimer un achat
const supprimerAchat = async (achat) => {
    const confirmation = confirm(
        `Voulez-vous vraiment supprimer l'achat ${achat.numero} ?`
    )

    if (!confirmation) return

    try {
        chargement.value = true

        await api.delete(`achats/${achat.id}/`)

        await chargerDonnees()

    } catch (error) {
        console.error('Erreur lors de la suppression :', error)

        erreur.value =
            error.response?.data?.paiement ||
            error.response?.data?.stock ||
            error.response?.data?.detail ||
            "Impossible de supprimer cet achat."
    } finally {
        chargement.value = false
    }
}



// Charger les données à l'ouverture de la page
onMounted(() => {
    chargerDonnees()
})

</script>

<style scoped>
/* Page principale */
.page-achats {
    padding: 20px;
}

/* En-tête */
.entete {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 25px;
    margin-top: 50px;
}

.entete h1 {
    font-size: 25px;
    font-weight: 700;
    margin: 0;
}

.entete p {
    color: #777;
    margin-top: 6px;
}

.badge {
    background: #e8f1ff;
    color: #2563eb;
    padding: 8px 14px;
    border-radius: 20px;
    font-weight: 600;
}

/* Statistiques */
.statistiques {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 18px;
    margin-bottom: 25px;
}

.carte-stat {
    background: white;
    padding: 22px;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
}

.carte-stat span {
    color: #777;
    font-size: 14px;
}

.carte-stat h2 {
    font-size: 21px;
    margin: 12px 0 0;
    font-weight: 700;
}

/* Adaptation aux petits écrans */
@media (max-width: 768px) {
    .statistiques {
        grid-template-columns: repeat(2, 1fr);
        gap: 12px;
    }

    .page-achats {
        padding: 12px;
    }

    .carte-stat {
        padding: 16px;
    }

    .carte-stat h2 {
        font-size: 17px;
    }
}

@media (max-width: 380px) {
    .statistiques {
        grid-template-columns: 1fr;
    }
}

/* // */
/* Zone des actions */
.actions {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 20px;
}

/* Bouton Historique */
.btn-historique {
    background: #0f9488;
    color: white;
    border: none;
    padding: 11px 20px;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
}

/* Bouton Liste des achats */
.btn-liste-achats {
    background: #0f9488;
    color: white;
    border: 1px solid #0f9488;
    padding: 11px 20px;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.3s ease;
}

.btn-liste-achats:hover {
    background: #0d766e;
    border-color: #0d766e;
    box-shadow: 0 5px 14px rgba(15, 148, 136, 0.25);
    transform: translateY(-2px);
}

.btn-liste-achats:active {
    transform: scale(0.97);
}

/* Zone historique */
.historique {
    background: white;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 22px;
}

.historique h2 {
    font-size: 19px;
    margin: 0 0 20px;
    color: #0f172a;
}

/* Message vide */
.message-vide {
    text-align: center;
    color: #64748b;
    padding: 35px 10px;
    font-size: 14px;
}

/* Bouton Ajouter */
.btn-ajouter {
    position: fixed;
    right: 30px;
    bottom: 30px;
    width: 58px;
    height: 58px;
    border: none;
    border-radius: 50%;
    background: #04ca5a;
    color: white;
    font-size: 32px;
    cursor: pointer;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

/* Animations sur ordinateur uniquement */
@media (hover: hover) and (pointer: fine) {
    .btn-historique {
        transition: background 0.3s ease, transform 0.3s ease;
    }

    .btn-historique:hover {
        background: #0f766e;
        transform: translateY(-2px);
    }

    .btn-ajouter {
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }

    .btn-ajouter:hover {
        transform: scale(1.08);
        box-shadow: 0 6px 16px rgba(4, 202, 90, 0.3);
    }

}

/* Ajustement mobile */
@media (max-width: 768px) {
    .btn-ajouter {
        right: 18px;
        bottom: 20px;
        width: 54px;
        height: 54px;
    }

    .historique {
        padding: 16px;
    }

}





/* / */
/* Style de base des cartes statistiques */
.carte-stat {
    transition: none;
}

/* Style de base des boutons */
.btn-historique,
.btn-ajouter {
    transition: none;
}

/* Animations uniquement sur les ordinateurs */
@media (hover: hover) and (pointer: fine) {

    .carte-stat {
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }

    .carte-stat:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.10);
    }

    .btn-historique {
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }

    .btn-historique:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 12px rgba(0, 0, 0, 0.12);
    }

    .btn-ajouter {
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }

    .btn-ajouter:hover {
        transform: scale(1.10) rotate(5deg);
        box-shadow: 0 8px 18px rgba(0, 0, 0, 0.18);
    }
}

/* Animation de l'historique : désactivée par défaut */
.historique-enter-active,
.historique-leave-active {
    transition: none;
}

/* Animation uniquement sur PC */
@media (hover: hover) and (pointer: fine) {

    .historique-enter-active,
    .historique-leave-active {
        transition: opacity 0.35s ease, transform 0.35s ease;
    }

    .historique-enter-from,
    .historique-leave-to {
        opacity: 0;
        transform: translateY(15px);
    }

    .historique-enter-to,
    .historique-leave-from {
        opacity: 1;
        transform: translateY(0);
    }
}

/* fenetre de achat */
/* Arrière-plan de la fenêtre */
.modal-overlay {
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.55);
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 15px;
    z-index: 1000;
    overflow-y: auto;
}

/* Contenu de la fenêtre */
.modal-contenu {
    background: white;
    width: 100%;
    max-width: 650px;
    max-height: 90vh;
    border-radius: 16px;
    overflow-y: auto;
    overflow-x: hidden;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.2);
}

/* En-tête */
.modal-entete {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 22px;
    border-bottom: 1px solid #e2e8f0;
}

.modal-entete h2 {
    margin: 0;
    color: #0f172a;
    font-size: 21px;
}

.modal-entete p {
    margin: 6px 0 0;
    color: #64748b;
    font-size: 14px;
}

/* Bouton fermer */
.btn-fermer {
    width: 35px;
    height: 35px;
    border: none;
    border-radius: 8px;
    background: #f1f5f9;
    color: #64748b;
    font-size: 25px;
    cursor: pointer;
}

/* Corps */
.modal-corps {
    padding: 22px;
    color: #64748b;
}

/* Animation sur ordinateur uniquement */
.modal-enter-active,
.modal-leave-active {
    transition: none;
}

@media (hover: hover) and (pointer: fine) {

    .modal-enter-active,
    .modal-leave-active {
        transition: opacity 0.3s ease, transform 0.3s ease;
    }

    .modal-enter-from,
    .modal-leave-to {
        opacity: 0;
    }

    .modal-enter-to,
    .modal-leave-from {
        opacity: 1;
    }
}

/* Adaptation mobile */
@media (max-width: 600px) {
    .modal-entete {
        padding: 17px;
    }

    .modal-corps {
        padding: 17px;
    }

    .modal-entete h2 {
        font-size: 18px;
    }
}







/* Champs du formulaire */
.champ-formulaire {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-bottom: 18px;
}

.champ-formulaire label {
    font-size: 14px;
    font-weight: 600;
    color: #0f172a;
}

.champ-formulaire input,
.champ-formulaire select {
    width: 100%;
    padding: 12px 14px;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    outline: none;
    font-size: 14px;
    background: white;
    color: #0f172a;
    box-sizing: border-box;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.champ-formulaire input:focus,
.champ-formulaire select:focus {
    border-color: #0f9488;
    box-shadow: 0 0 0 3px rgba(15, 148, 136, 0.12);
}

/* Section des articles */
.section-articles {
    margin-top: 25px;
}

.titre-section {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 18px;
}

.titre-section h3 {
    font-size: 17px;
    color: #0f172a;
    margin: 0;
}

.btn-ajouter-ligne {
    background: #0f9488;
    color: white;
    border: none;
    padding: 9px 14px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
}

/* Ligne d'achat */
.ligne-achat {
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 16px;
    margin-bottom: 15px;
    background: #f8fafc;
}

.champs-ligne {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 15px;
}

.sous-total-ligne {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 14px;
    color: #64748b;
}

.sous-total-ligne strong {
    color: #0f9488;
    font-size: 15px;
}

.btn-supprimer-ligne {
    border: none;
    background: #fee2e2;
    color: #dc2626;
    padding: 7px 12px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 12px;
    font-weight: 600;
}

/* Résumé de l'achat */
.resume-achat {
    background: #f0fdfa;
    border: 1px solid #ccfbf1;
    border-radius: 10px;
    padding: 18px;
    margin: 25px 0;
}

.resume-achat>div:not(.champ-formulaire) {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 15px;
    color: #64748b;
    font-size: 14px;
}

.resume-achat strong {
    color: #0f9488;
    font-size: 17px;
}

/* Message d'erreur */
.message-erreur {
    background: #fee2e2;
    color: #dc2626;
    padding: 12px;
    border-radius: 8px;
    font-size: 13px;
}

/* Boutons du formulaire */
.actions-formulaire {
    display: flex;
    justify-content: flex-end;
    gap: 12px;
    margin-top: 25px;
}

.btn-annuler,
.btn-enregistrer {
    padding: 11px 18px;
    border: none;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
}

.btn-annuler {
    background: #f1f5f9;
    color: #475569;
}

.btn-enregistrer {
    background: #0f9488;
    color: white;
}

.btn-enregistrer:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

/* Animations sur ordinateur uniquement */
@media (hover: hover) and (pointer: fine) {

    .btn-ajouter-ligne,
    .btn-enregistrer,
    .btn-annuler,
    .btn-supprimer-ligne {
        transition: transform 0.25s ease, background 0.25s ease;
    }

    .btn-ajouter-ligne:hover,
    .btn-enregistrer:hover {
        background: #0f766e;
        transform: translateY(-2px);
    }

    .btn-annuler:hover {
        transform: translateY(-2px);
        background: #e2e8f0;
    }

    .btn-supprimer-ligne:hover {
        transform: translateY(-2px);
        background: #fecaca;
    }
}

/* Adaptation mobile */
@media (max-width: 600px) {
    .champs-ligne {
        grid-template-columns: 1fr;
        gap: 0;
    }

    .titre-section {
        align-items: flex-start;
        flex-direction: column;
    }

    .actions-formulaire {
        flex-direction: column-reverse;
    }

    .btn-annuler,
    .btn-enregistrer {
        width: 100%;
    }

    .modal-contenu {
        max-height: 90vh;
        overflow-y: auto;
    }
}


/* Défilement du formulaire */
.modal-contenu {
    scrollbar-width: thin;
    scrollbar-color: #0f9488 #f1f5f9;
}

.modal-contenu::-webkit-scrollbar {
    width: 7px;
}

.modal-contenu::-webkit-scrollbar-thumb {
    background: #0f9488;
    border-radius: 10px;
}

.modal-contenu::-webkit-scrollbar-track {
    background: #f1f5f9;
}

/* Tableau responsive */
.tableau-responsive {
    width: 100%;
    overflow-x: auto;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    background: white;
}

/* Tableau des achats */
.tableau-achats {
    width: 100%;
    min-width: 850px;
    border-collapse: collapse;
    text-align: left;
}

.tableau-achats thead {
    background: #f0fdfa;
}

.tableau-achats th {
    padding: 15px;
    color: #0f766e;
    font-size: 13px;
    font-weight: 700;
    white-space: nowrap;
    border-bottom: 1px solid #e2e8f0;
}

.tableau-achats td {
    padding: 15px;
    color: #475569;
    font-size: 13px;
    border-bottom: 1px solid #e2e8f0;
    white-space: nowrap;
}

.tableau-achats tbody tr:last-child td {
    border-bottom: none;
}

/* Survol des lignes sur ordinateur uniquement */
@media (hover: hover) and (pointer: fine) {
    .tableau-achats tbody tr {
        transition: background 0.2s ease;
    }

    .tableau-achats tbody tr:hover {
        background: #f0fdfa;
    }
}

/* Adaptation mobile */
@media (max-width: 768px) {

    .tableau-achats th,
    .tableau-achats td {
        padding: 12px;
        font-size: 12px;
    }
}


/* Badge des statuts */
.badge-statut {
    display: inline-block;
    padding: 6px 11px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
    white-space: nowrap;
}

/* Achat payé */
.statut-payee {
    background: #dcfce7;
    color: #15803d;
}

/* Achat partiellement payé */
.statut-partielle {
    background: #fef3c7;
    color: #b45309;
}

/* Achat impayé */
.statut-impayee {
    background: #fee2e2;
    color: #dc2626;
}

/* Actions dans l'historique des achats */
.actions-achat {
    display: flex;
    align-items: center;
    gap: 8px;
}

.btn-modifier-achat,
.btn-supprimer-achat {
    border: none;
    padding: 7px 12px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: 0.2s;
}

.btn-modifier-achat {
    background: #dbeafe;
    color: #1d4ed8;
}

.btn-modifier-achat:hover {
    background: #bfdbfe;
}

.btn-supprimer-achat {
    background: #fee2e2;
    color: #dc2626;
}

.btn-supprimer-achat:hover {
    background: #fecaca;
}

/* ============================= */
/* LISTE DES ACHATS */
/* ============================= */

.liste-achats {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 20px;
    margin-bottom: 25px;
    animation: apparitionListe 0.4s ease;
}

.liste-achats h2 {
    font-size: 20px;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 20px;
}

/* Une seule colonne sur PC et téléphone */
.cartes-achats {
    display: grid;
    grid-template-columns: 1fr;
    gap: 15px;
}

/* Carte individuelle */
.carte-achat {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-left: 4px solid #0f9488;
    border-radius: 12px;
    padding: 18px;
    transition: all 0.3s ease;
    animation: apparitionCarte 0.5s ease both;
}

/* Animation et couleur au survol */
.carte-achat {
    transition:
        transform 0.35s ease,
        box-shadow 0.35s ease,
        border-color 0.35s ease,
        background 0.35s ease;
}

@media (hover: hover) and (pointer: fine) {
    .carte-achat:hover {
        border: 1px solid #0f9488;
        border-left: 6px solid #0f9488;
        background: #f0fdfa;
        box-shadow: 0 10px 25px rgba(15, 148, 136, 0.22);
        transform: translateY(-6px) scale(1.01);
    }
}

/* En-tête de la carte */
.carte-achat-entete {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding-bottom: 14px;
    border-bottom: 1px solid #e2e8f0;
}

.carte-achat-entete h3 {
    color: #0f172a;
    font-size: 16px;
    font-weight: 700;
    margin-bottom: 5px;
}

.carte-achat-entete span {
    color: #64748b;
    font-size: 13px;
}

/* Statut */
.badge-statut {
    background: #ccfbf1;
    color: #0f766e !important;
    padding: 6px 10px;
    border-radius: 20px;
    font-size: 12px !important;
    font-weight: 600;
    white-space: nowrap;
}

/* Achat entièrement payé */
.badge-statut.statut-payee {
    background: #dcfce7;
    color: #15803d !important;
    border: 1px solid #86efac;
}

/* Achat partiellement payé */
.badge-statut.statut-partielle {
    background: #ffedd5;
    color: #c2410c !important;
    border: 1px solid #fdba74;
}

/* Achat impayé */
.badge-statut.statut-impayee {
    background: #fee2e2;
    color: #b91c1c !important;
    border: 1px solid #fca5a5;
}

/* Informations */
.carte-achat-infos {
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    padding: 14px 0;
    color: #64748b;
    font-size: 13px;
}

/* Résumé financier */
.carte-achat-resume {
    display: grid;
    grid-template-columns: 1fr;
    gap: 10px;
    background: #f8fafc;
    border-radius: 10px;
    padding: 14px;
}

.carte-achat-resume div {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
}

.carte-achat-resume span {
    color: #64748b;
    font-size: 13px;
}

.carte-achat-resume strong {
    color: #0f172a;
    font-size: 14px;
    text-align: right;
}

/* Montant payé */
.carte-achat-resume div:nth-child(2) strong {
    color: #16a34a;
}

/* Reste à payer */
.carte-achat-resume div:nth-child(3) strong {
    color: #ea580c;
}

/* Actions */
.carte-achat-actions {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
    margin-top: 15px;
}

.carte-achat-actions button {
    border: 1px solid #0f9488;
    background: #ffffff;
    color: #0f9488;
    padding: 8px 14px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.3s ease;
}

.carte-achat-actions button:hover {
    background: #0f9488;
    color: #ffffff;
}

/* Message vide */
.liste-achats .message-vide {
    text-align: center;
    color: #64748b;
    padding: 25px 10px;
}

/* Animations */
@keyframes apparitionListe {
    from {
        opacity: 0;
        transform: translateY(10px);
    }

    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes apparitionCarte {
    from {
        opacity: 0;
        transform: translateY(15px);
        border-color: #0f9488;
    }

    to {
        opacity: 1;
        transform: translateY(0);
        border-color: #e2e8f0;
    }
}


/* Fenêtre des détails d'achat */
.details-overlay {
    position: fixed;
    inset: 0;
    z-index: 2000;
    background: rgba(15, 23, 42, 0.58);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 16px;
    overflow-y: auto;
}

.details-modal {
    width: min(900px, 100%);
    max-height: 90vh;
    overflow-y: auto;
    background: #fff;
    border-radius: 16px;
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.25);
    animation: apparitionDetails 0.3s ease;
}

.details-entete {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20px 24px;
    border-bottom: 1px solid #e2e8f0;
    background: #f0fdfa;
}

.details-entete h2 {
    margin: 0;
    color: #0f172a;
    font-size: 20px;
}

.details-entete p {
    margin: 5px 0 0;
    color: #0f9488;
    font-weight: 600;
}

.btn-fermer-details {
    border: 0;
    background: #e2e8f0;
    color: #334155;
    width: 36px;
    height: 36px;
    border-radius: 50%;
    font-size: 24px;
    cursor: pointer;
}

.details-contenu {
    padding: 22px 24px;
}

.details-contenu h3 {
    margin: 18px 0 12px;
    color: #0f766e;
    font-size: 16px;
}

.details-informations {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
}

.details-informations div {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 12px;
    min-width: 0;
}

.details-informations span,
.details-financier span {
    display: block;
    color: #64748b;
    font-size: 12px;
    margin-bottom: 6px;
}

.details-informations strong {
    color: #0f172a;
    font-size: 14px;
    overflow-wrap: anywhere;
}

.details-table-container {
    overflow-x: auto;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

.details-table {
    width: 100%;
    border-collapse: collapse;
    min-width: 580px;
}

.details-table th {
    background: #f0fdfa;
    color: #0f766e;
    text-align: left;
    padding: 12px;
    font-size: 13px;
}

.details-table td {
    padding: 12px;
    border-top: 1px solid #e2e8f0;
    font-size: 13px;
    color: #334155;
}

.details-financier {
    background: #f8fafc;
    border-radius: 10px;
    padding: 14px;
}

.details-financier div {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    padding: 8px 0;
}

.details-financier strong {
    text-align: right;
}

.details-paye {
    color: #16a34a;
}

.details-reste {
    color: #ea580c;
}

.details-pied {
    display: flex;
    justify-content: flex-end;
    padding: 0 24px 20px;
}

.details-pied button {
    background: #0f9488;
    color: #fff;
    border: 0;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    cursor: pointer;
}

@keyframes apparitionDetails {
    from {
        opacity: 0;
        transform: translateY(15px) scale(0.98);
    }

    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

@media (max-width: 600px) {
    .details-overlay {
        padding: 8px;
        align-items: flex-start;
    }

    .details-modal {
        max-height: 95vh;
        border-radius: 12px;
        margin: auto 0;
    }

    .details-entete,
    .details-contenu {
        padding: 16px;
    }

    .details-informations {
        grid-template-columns: 1fr;
    }

    .details-pied {
        padding: 0 16px 16px;
    }
}

/* Historique des paiements */
.historique-paiements {
    margin-top: 25px;
    padding-top: 15px;
    border-top: 1px solid #e2e8f0;
}

.paiements-entete {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 15px;
}

.paiements-entete h3 {
    margin: 0;
}

.btn-ajouter-paiement {
    background: #0f9488;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 15px;
    font-weight: 600;
    cursor: pointer;
    transition: 0.3s;
}

.btn-ajouter-paiement:hover {
    background: #0f766e;
    transform: translateY(-2px);
}

.liste-paiements {
    display: flex;
    flex-direction: column;
    gap: 10px;
}

.carte-paiement {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
    padding: 14px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-left: 4px solid #0f9488;
    border-radius: 10px;
}

.carte-paiement>div {
    display: flex;
    flex-direction: column;
    gap: 5px;
}

.carte-paiement strong {
    color: #0f766e;
    font-size: 15px;
}

.carte-paiement span,
.carte-paiement small {
    color: #64748b;
    font-size: 12px;
}

.resume-paiement {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 15px;
    margin-bottom: 20px;
    background: #f0fdfa;
    border: 1px solid #99f6e4;
    border-radius: 10px;
}

.resume-paiement span {
    color: #0f766e;
    font-weight: 600;
}

.resume-paiement strong {
    color: #ea580c;
    font-size: 18px;
}

.champ-paiement {
    display: flex;
    flex-direction: column;
    gap: 7px;
    margin-bottom: 17px;
}

.champ-paiement label {
    color: #334155;
    font-size: 14px;
    font-weight: 600;
}

.champ-paiement input,
.champ-paiement select,
.champ-paiement textarea {
    width: 100%;
    padding: 12px;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    font-family: inherit;
    font-size: 14px;
    outline: none;
    box-sizing: border-box;
}

.champ-paiement input:focus,
.champ-paiement select:focus,
.champ-paiement textarea:focus {
    border-color: #0f9488;
    box-shadow: 0 0 0 3px rgba(15, 148, 136, 0.12);
}

.btn-annuler-paiement {
    background: #e2e8f0 !important;
    color: #334155 !important;
}

.formulaire-paiement-modal {
    width: min(550px, 100%);
}

@media (max-width: 600px) {
    .carte-paiement {
        align-items: flex-start;
        flex-direction: column;
    }

    .resume-paiement {
        align-items: flex-start;
        flex-direction: column;
    }

    .paiements-entete {
        align-items: flex-start;
        flex-direction: column;
    }
}


/* Zone des filtres */
.filtres-achats {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 12px;
    padding: 18px;
    margin-bottom: 20px;
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
}

/* Champ de recherche */
.champ-recherche-achat {
    flex: 1;
    min-width: 220px;
    padding: 11px 14px;
    border: 1px solid #d1d5db;
    border-radius: 8px;
    font-size: 14px;
    outline: none;
    transition: border-color 0.2s, box-shadow 0.2s;
}

.champ-recherche-achat:focus {
    border-color: #0d9488;
    box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.12);
}

/* Listes déroulantes */
.select-filtre-achat {
    min-width: 160px;
    padding: 11px 12px;
    border: 1px solid #d1d5db;
    border-radius: 8px;
    background: #ffffff;
    font-size: 14px;
    cursor: pointer;
    outline: none;
}

.select-filtre-achat:focus {
    border-color: #0d9488;
}

/* Champs de date */
.champ-date-achat {
    padding: 10px 12px;
    border: 1px solid #d1d5db;
    border-radius: 8px;
    font-size: 14px;
    outline: none;
}

.champ-date-achat:focus {
    border-color: #0d9488;
}

/* Bouton de réinitialisation */
.btn-reinitialiser-filtres {
    padding: 11px 16px;
    border: none;
    border-radius: 8px;
    background: #f3f4f6;
    color: #374151;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.2s, transform 0.2s;
}

.btn-reinitialiser-filtres:hover {
    background: #e5e7eb;
    transform: translateY(-1px);
}

/* Adaptation aux petits écrans */
@media (max-width: 768px) {
    .filtres-achats {
        flex-direction: column;
        align-items: stretch;
    }

    .champ-recherche-achat,
    .select-filtre-achat,
    .champ-date-achat,
    .btn-reinitialiser-filtres {
        width: 100%;
        box-sizing: border-box;
    }
}

</style>