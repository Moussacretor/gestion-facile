import axios from 'axios'

let jetonCsrf = null
let initialisationCsrfEnCours = null

const urlApiConfiguree = import.meta.env.VITE_API_BASE_URL?.trim()
const urlApiParDefaut = import.meta.env.DEV
  ? 'http://localhost:8000/api/'
  : '/api/'

// En production, l’URL complète de l’API doit être fournie au build si elle est sur un autre domaine.
const baseURL = normaliserBaseUrl(urlApiConfiguree || urlApiParDefaut)

function normaliserBaseUrl(url) {
  return `${url.replace(/\/+$/, '')}/`
}

const api = axios.create({
  baseURL,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Chaque requête mutante attend le jeton CSRF; les appels concurrents partagent le même bootstrap.
api.interceptors.request.use(async config => {
  if (!['get', 'head', 'options'].includes(config.method?.toLowerCase())) {
    if (!jetonCsrf) await initialiserProtectionCsrf()
    config.headers.set('X-CSRFToken', jetonCsrf)
  }
  return config
})

api.interceptors.response.use(
  reponse => reponse,
  erreur => {
    erreur.categorieApi = categoriserErreur(erreur)
    erreur.messageUtilisateur = messageErreurApi(erreur)
    erreur.messageAxiosOriginale = erreur.message
    erreur.message = erreur.messageUtilisateur

    // Seuls un 401 hors connexion ou le 403 DRF anonyme signalent une session expirée.
    if (reponseIndiqueSessionExpiree(erreur)) {
      effacerProtectionCsrf()
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('gestion-facile:session-expiree'))
      }
    }
    return Promise.reject(erreur)
  },
)

export async function initialiserProtectionCsrf({ forcer = false } = {}) {
  if (forcer) {
    jetonCsrf = null
    initialisationCsrfEnCours = null
  }
  if (jetonCsrf) return jetonCsrf
  if (initialisationCsrfEnCours) return initialisationCsrfEnCours

  initialisationCsrfEnCours = api.get('auth/csrf/')
    .then(reponse => {
      const jeton = reponse.data?.csrf_token
      if (typeof jeton !== 'string' || !jeton) {
        throw new Error('Le serveur n’a pas fourni de jeton CSRF valide.')
      }
      jetonCsrf = jeton
      return jetonCsrf
    })
    .finally(() => {
      initialisationCsrfEnCours = null
    })

  return initialisationCsrfEnCours
}

export function effacerProtectionCsrf() {
  jetonCsrf = null
  initialisationCsrfEnCours = null
}

function categoriserErreur(erreur) {
  const statut = erreur.response?.status
  if (!erreur.response) return erreur.code === 'ERR_CANCELED' ? 'annulation' : 'reseau'
  if (statut === 400) return 'validation'
  if (statut === 401) return 'authentification'
  if (statut === 403) return 'permission-ou-csrf'
  if (statut === 404) return 'introuvable'
  if (statut >= 500) return 'serveur'
  return 'http'
}

function reponseIndiqueSessionExpiree(erreur) {
  const statut = erreur.response?.status
  const url = String(erreur.config?.url || '')
  if (url.includes('auth/connexion/')) return false
  if (statut === 401) return true
  const detail = erreur.response?.data?.detail
  return statut === 403
    && typeof detail === 'string'
    && detail.toLowerCase().includes('authentication credentials were not provided')
}

function texteReponse(reponse) {
  if (typeof reponse === 'string') return /^\s*</.test(reponse) ? '' : reponse
  if (!reponse || typeof reponse !== 'object') return ''

  const priorite = reponse.detail ?? reponse.message ?? reponse.non_field_errors
  if (typeof priorite === 'string') return /^\s*</.test(priorite) ? '' : priorite
  if (Array.isArray(priorite)) return priorite.filter(Boolean).join(' ')

  return Object.entries(reponse)
    .map(([champ, valeur]) => {
      const messages = Array.isArray(valeur) ? valeur : [valeur]
      const texte = messages.filter(item => typeof item === 'string').join(' ')
      return texte ? `${champ}: ${texte}` : ''
    })
    .filter(Boolean)
    .join(' · ')
}

// Garde le détail Django lorsqu’il existe et fournit un message de repli selon le statut.
export function messageErreurApi(erreur) {
  const detail = texteReponse(erreur.response?.data)
  if (detail) return detail

  const messages = {
    annulation: 'La requête a été interrompue.',
    reseau: 'Le serveur API est inaccessible. Vérifiez la connexion et l’adresse de l’API.',
    validation: 'Les informations envoyées sont invalides.',
    authentification: 'La session a expiré ou une authentification est requise.',
    'permission-ou-csrf': 'Accès refusé. Vérifiez la session, le jeton CSRF et les permissions.',
    introuvable: 'La ressource demandée est introuvable.',
    serveur: 'Le serveur a rencontré une erreur. Réessayez plus tard.',
  }
  return messages[erreur.categorieApi || categoriserErreur(erreur)] || 'La requête a échoué.'
}

export { baseURL as URL_BASE_API }

export default api
