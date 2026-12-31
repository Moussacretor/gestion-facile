import api from './api'

// Ces appels reprennent les routes réellement déclarées dans config/urls.py.
export async function listerMembresEntreprise() {
  const reponse = await api.get('entreprise/membres/')
  return reponse.data
}

export async function creerMembreEntreprise(donnees) {
  const reponse = await api.post('entreprise/membres/', donnees)
  return reponse.data
}

export async function modifierMembreEntreprise(id, donnees) {
  const reponse = await api.patch(`entreprise/membres/${id}/`, donnees)
  return reponse.data
}

export async function listerEntreprisesPlateforme() {
  const reponse = await api.get('plateforme/entreprises/')
  return reponse.data
}

export async function creerEntreprisePlateforme(donnees) {
  const reponse = await api.post('plateforme/entreprises/', donnees)
  return reponse.data
}

export async function modifierEntreprisePlateforme(id, donnees) {
  const reponse = await api.patch(`plateforme/entreprises/${id}/`, donnees)
  return reponse.data
}

export async function listerMembresPlateforme(entrepriseId) {
  const reponse = await api.get('plateforme/membres/', { params: { entreprise_id: entrepriseId } })
  return reponse.data
}

export async function creerMembrePlateforme(donnees) {
  const reponse = await api.post('plateforme/membres/', donnees)
  return reponse.data
}

export async function modifierMembrePlateforme(id, donnees) {
  const reponse = await api.patch(`plateforme/membres/${id}/`, donnees)
  return reponse.data
}

export async function rechercherUtilisateursPlateforme(search) {
  const reponse = await api.get('plateforme/utilisateurs/', { params: { search } })
  return reponse.data
}
