import api, { effacerProtectionCsrf, initialiserProtectionCsrf } from './api'

// Les actions d’authentification réutilisent l’instance Axios et sa protection CSRF.
export async function seConnecter(identifiants) {
  await initialiserProtectionCsrf()
  const reponse = await api.post('auth/connexion/', identifiants)
  // Django fait tourner le secret CSRF pendant l’ouverture de session.
  await initialiserProtectionCsrf({ forcer: true })
  return reponse.data
}

export async function seDeconnecter() {
  try {
    await api.post('auth/deconnexion/')
  } finally {
    effacerProtectionCsrf()
  }
}

export async function obtenirIdentite() {
  const reponse = await api.get('auth/identite/')
  return reponse.data
}

export async function selectionnerEntrepriseActive(entrepriseId) {
  const reponse = await api.post('auth/entreprise-active/', {
    entreprise_id: entrepriseId,
  })
  return reponse.data
}

export async function changerMotDePasse(donnees) {
  const reponse = await api.post('auth/mot-de-passe/', donnees)
  return reponse.data
}
