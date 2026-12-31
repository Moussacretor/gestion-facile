from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from utilisateurs.api_test_helpers import EntrepriseAPITestCase
from utilisateurs.models import AppartenanceEntreprise, Entreprise
from utilisateurs.permissions import CLE_SESSION_ENTREPRISE

from .models import Client


class ClientApiIsolationTests(EntrepriseAPITestCase):
    """Vérifie l'isolation des clients et les rôles autorisés dans leur tenant."""

    def test_creation_utilise_l_entreprise_active_et_ignore_un_identifiant_forge(self):
        entreprise_etrangere = Entreprise.objects.create(nom="Autre entreprise clients")
        reponse_locale = self.client.post("/api/clients/", {
            "nom": "Client local",
            "entreprise_id": entreprise_etrangere.pk,
        }, format="json")

        utilisateur_etranger = get_user_model().objects.create_user(
            username="admin-clients-etranger",
            password="Secret-client-test-123!",
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=utilisateur_etranger,
            entreprise=entreprise_etrangere,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )
        autre_client = APIClient()
        autre_client.force_login(utilisateur_etranger)
        session = autre_client.session
        session[CLE_SESSION_ENTREPRISE] = entreprise_etrangere.pk
        session.save()
        reponse_etrangere = autre_client.post("/api/clients/", {
            "nom": "Client autre entreprise",
        }, format="json")

        self.assertEqual(reponse_locale.status_code, 201)
        self.assertEqual(reponse_etrangere.status_code, 201)
        self.assertEqual(
            Client.objects.get(pk=reponse_locale.data["id"]).entreprise_id,
            self.entreprise.pk,
        )
        self.assertEqual(
            Client.objects.get(pk=reponse_etrangere.data["id"]).entreprise_id,
            entreprise_etrangere.pk,
        )

    def test_client_etranger_est_absent_des_listes_et_inaccessible_par_identifiant(self):
        client_etranger = Client.objects.create(
            entreprise=Entreprise.objects.create(nom="Tenant client privé"),
            nom="Client confidentiel",
            telephone="70000000",
        )
        detail = self.client.get(f"/api/clients/{client_etranger.pk}/")
        modification = self.client.patch(
            f"/api/clients/{client_etranger.pk}/",
            {"nom": "Nom modifié par un autre tenant"},
            format="json",
        )
        suppression = self.client.delete(f"/api/clients/{client_etranger.pk}/")
        liste = self.client.get("/api/clients/")

        self.assertEqual(detail.status_code, 404)
        self.assertEqual(modification.status_code, 404)
        self.assertEqual(suppression.status_code, 404)
        self.assertEqual([client["id"] for client in liste.data], [])
        client_etranger.refresh_from_db()
        self.assertEqual(client_etranger.nom, "Client confidentiel")

    def test_recherche_ne_retourne_que_les_clients_de_l_entreprise_active(self):
        client_local = Client.objects.create(
            entreprise=self.entreprise,
            nom="Mariam Diallo",
            telephone="76000001",
        )
        Client.objects.create(
            entreprise=Entreprise.objects.create(nom="Tenant recherche"),
            nom="Mariam Diallo",
            telephone="76000002",
        )

        reponse = self.client.get("/api/clients/?search=Mariam")

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual([client["id"] for client in reponse.data], [client_local.pk])

    def test_roles_gerant_et_vendeur_conservent_leurs_droits_clients(self):
        gerant = get_user_model().objects.create_user(
            username="gerant-clients-test",
            password="Secret-client-test-123!",
        )
        vendeur = get_user_model().objects.create_user(
            username="vendeur-clients-test",
            password="Secret-client-test-123!",
        )
        for utilisateur, role in (
            (gerant, AppartenanceEntreprise.GERANT),
            (vendeur, AppartenanceEntreprise.VENDEUR),
        ):
            AppartenanceEntreprise.objects.create(
                utilisateur=utilisateur,
                entreprise=self.entreprise,
                role=role,
            )

        self.client.force_login(gerant)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
        session.save()
        creation_gerant = self.client.post(
            "/api/clients/", {"nom": "Client gérant"}, format="json"
        )
        self.assertEqual(creation_gerant.status_code, 201)

        self.client.force_login(vendeur)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
        session.save()
        creation_vendeur = self.client.post(
            "/api/clients/", {"nom": "Client vendeur"}, format="json"
        )
        self.assertEqual(creation_vendeur.status_code, 201)
        self.assertEqual(self.client.get("/api/clients/").status_code, 200)
        suppression_vendeur = self.client.delete(
            f"/api/clients/{creation_vendeur.data['id']}/"
        )
        self.assertEqual(suppression_vendeur.status_code, 403)
        self.assertTrue(Client.objects.filter(pk=creation_vendeur.data["id"]).exists())

    def test_acces_anonyme_refuse(self):
        client_anonyme = APIClient()
        self.assertEqual(client_anonyme.get("/api/clients/").status_code, 403)
