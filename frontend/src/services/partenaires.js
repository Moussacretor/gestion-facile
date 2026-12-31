import api from './api'

// Les recherches utilisent SearchFilter côté DRF et restent filtrées par tenant.
export async function listerClients(recherche = '') {
  const reponse = await api.get('clients/', { params: recherche ? { search: recherche } : {} })
  return reponse.data?.results ?? reponse.data
}

export async function obtenirClient(id) {
  const reponse = await api.get(`clients/${id}/`)
  return reponse.data
}

export async function creerClient(donnees) {
  const reponse = await api.post('clients/', donnees)
  return reponse.data
}

export async function modifierClient(id, donnees) {
  const reponse = await api.patch(`clients/${id}/`, donnees)
  return reponse.data
}

export async function listerFournisseurs(recherche = '') {
  const reponse = await api.get('fournisseurs/', { params: recherche ? { search: recherche } : {} })
  return reponse.data?.results ?? reponse.data
}

export async function obtenirFournisseur(id) {
  const reponse = await api.get(`fournisseurs/${id}/`)
  return reponse.data
}

export async function creerFournisseur(donnees) {
  const reponse = await api.post('fournisseurs/', donnees)
  return reponse.data
}

export async function modifierFournisseur(id, donnees) {
  const reponse = await api.patch(`fournisseurs/${id}/`, donnees)
  return reponse.data
}
