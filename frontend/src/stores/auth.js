import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  obtenirIdentite,
  seConnecter as ouvrirSession,
  seDeconnecter as fermerSession,
  selectionnerEntrepriseActive,
} from '../services/auth'

export const useAuthStore = defineStore('authentification', () => {
  const identite = ref(null)
  const chargement = ref(false)
  const connexionEnCours = ref(false)
  const initialisee = ref(false)
  const erreurInitialisation = ref('')
  let initialisationEnCours = null

  const estConnecte = computed(() => Boolean(identite.value))
  const entrepriseActive = computed(() => identite.value?.entreprise_active || null)
  const appartenances = computed(() => identite.value?.appartenances || [])
  const roleActif = computed(() => entrepriseActive.value?.role || '')
  const estSuperadministrateurPlateforme = computed(() => Boolean(identite.value?.superadministrateur_plateforme))

  function definirIdentite(reponse) {
    identite.value = reponse
    erreurInitialisation.value = ''
  }

  function effacerIdentite() {
    identite.value = null
    initialisee.value = true
  }

  // L'identité relue depuis Django est la seule preuve de session côté client.
  async function initialiser() {
    if (initialisee.value) return estConnecte.value
    if (initialisationEnCours) return initialisationEnCours

    chargement.value = true
    initialisationEnCours = obtenirIdentite()
      .then(reponse => {
        definirIdentite(reponse)
        return true
      })
      .catch(erreur => {
        if ([401, 403].includes(erreur.response?.status)) {
          effacerIdentite()
          return false
        }
        erreurInitialisation.value = erreur.messageUtilisateur || 'Impossible de vérifier la session.'
        throw erreur
      })
      .finally(() => {
        initialisee.value = true
        chargement.value = false
        initialisationEnCours = null
      })

    return initialisationEnCours
  }

  async function connecter(identifiants) {
    connexionEnCours.value = true
    erreurInitialisation.value = ''
    try {
      definirIdentite(await ouvrirSession(identifiants))

      // Une entreprise unique est sélectionnée par l'API; plusieurs restent au choix de l'utilisateur.
      if (!entrepriseActive.value && appartenances.value.length === 1) {
        await choisirEntreprise(appartenances.value[0].entreprise_id)
      }
      initialisee.value = true
      return identite.value
    } finally {
      connexionEnCours.value = false
    }
  }

  async function choisirEntreprise(entrepriseId) {
    // Le serveur valide l'appartenance et place le tenant dans la session Django.
    definirIdentite(await selectionnerEntrepriseActive(entrepriseId))
    return identite.value
  }

  async function actualiserIdentite() {
    chargement.value = true
    try {
      definirIdentite(await obtenirIdentite())
      initialisee.value = true
      return identite.value
    } finally {
      chargement.value = false
    }
  }

  async function deconnecter() {
    try {
      await fermerSession()
    } finally {
      effacerIdentite()
    }
  }

  return {
    identite,
    chargement,
    connexionEnCours,
    initialisee,
    erreurInitialisation,
    estConnecte,
    entrepriseActive,
    appartenances,
    roleActif,
    estSuperadministrateurPlateforme,
    initialiser,
    connecter,
    choisirEntreprise,
    actualiserIdentite,
    deconnecter,
    effacerIdentite,
  }
})
