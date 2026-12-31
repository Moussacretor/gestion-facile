from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from utilisateurs.models import AppartenanceEntreprise, Entreprise
from utilisateurs.permissions import CLE_SESSION_ENTREPRISE


class ClientApiEntrepriseMixin:
    """Fournit une session authentifiée avec une appartenance tenant active."""

    def setUp(self):
        super().setUp()
        self.entreprise = Entreprise.objects.create(nom="Entreprise de test API")
        self.utilisateur_api = get_user_model().objects.create_user(
            username="utilisateur-api-test",
            password="Secret-test-api-123!",
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=self.utilisateur_api,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )
        self.client.force_login(self.utilisateur_api)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
        session.save()


class EntrepriseAPITestCase(ClientApiEntrepriseMixin, APITestCase):
    """Base commune des tests d'API métier authentifiés."""
