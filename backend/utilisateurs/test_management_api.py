from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import AppartenanceEntreprise, Entreprise
from .permissions import CLE_SESSION_ENTREPRISE


class ApiGestionMultiEntrepriseTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.entreprise = Entreprise.objects.create(nom="Tenant API principal")
        self.admin = User.objects.create_user(username="admin-api", password="Secret-api-123!")
        self.admin_appartenance = AppartenanceEntreprise.objects.create(
            utilisateur=self.admin,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )
        self.client.force_login(self.admin)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
        session.save()

    def connecter(self, utilisateur, entreprise=None):
        self.client.force_login(utilisateur)
        session = self.client.session
        if entreprise is not None:
            session[CLE_SESSION_ENTREPRISE] = entreprise.pk
        else:
            session.pop(CLE_SESSION_ENTREPRISE, None)
        session.save()

    def creer_superadministrateur(self):
        utilisateur = get_user_model().objects.create_superuser(
            username="plateforme-api",
            email="plateforme@example.test",
            password="Secret-plateforme-123!",
        )
        self.connecter(utilisateur)
        return utilisateur

    def test_entreprise_reservee_a_la_plateforme_et_premier_admin_est_cree(self):
        refuse = self.client.post("/api/plateforme/entreprises/", {}, format="json")
        self.assertEqual(refuse.status_code, 403)

        superadmin = self.creer_superadministrateur()
        reponse = self.client.post(
            "/api/plateforme/entreprises/",
            {
                "nom": "Nouvelle entreprise API",
                "devise": "XOF",
                "administrateur_id": self.admin.pk,
            },
            format="json",
        )
        self.assertEqual(reponse.status_code, 201, reponse.data)
        nouvelle = Entreprise.objects.get(nom="Nouvelle entreprise API")
        appartenance = AppartenanceEntreprise.objects.get(entreprise=nouvelle, utilisateur=self.admin)
        self.assertEqual(appartenance.role, AppartenanceEntreprise.ADMINISTRATEUR)
        self.assertTrue(appartenance.active)
        self.assertTrue(superadmin.is_superuser)

    def test_creation_entreprise_nouvel_admin_hache_le_mot_de_passe_et_refuse_privileges(self):
        self.creer_superadministrateur()
        reponse = self.client.post(
            "/api/plateforme/entreprises/",
            {
                "nom": "Entreprise avec nouvel admin",
                "nouvel_administrateur": {
                    "username": "premier-admin-api",
                    "email": "premier@example.test",
                    "password": "MotDePasse-Initial-983!",
                },
            },
            format="json",
        )
        self.assertEqual(reponse.status_code, 201, reponse.data)
        admin = get_user_model().objects.get(username="premier-admin-api")
        self.assertTrue(admin.check_password("MotDePasse-Initial-983!"))
        self.assertFalse(admin.is_staff)
        self.assertFalse(admin.is_superuser)
        self.assertNotIn("password", str(reponse.data).lower())

        refuse = self.client.post(
            "/api/plateforme/entreprises/",
            {"nom": "Payload interdit", "administrateur_id": self.admin.pk, "nouvel_administrateur": {"username": "xx", "password": "xx", "is_superuser": True}},
            format="json",
        )
        self.assertEqual(refuse.status_code, 400)
        self.assertFalse(Entreprise.objects.filter(nom="Payload interdit").exists())

    def test_membres_tenant_isoles_et_roles_superieurs_interdits(self):
        autre = Entreprise.objects.create(nom="Tenant API étranger")
        membre_etranger = AppartenanceEntreprise.objects.create(
            utilisateur=get_user_model().objects.create_user(username="membre-etranger"),
            entreprise=autre,
            role=AppartenanceEntreprise.VENDEUR,
        )
        liste = self.client.get("/api/entreprise/membres/")
        self.assertEqual(liste.status_code, 200)
        self.assertEqual([item["id"] for item in liste.data], [self.admin_appartenance.pk])
        self.assertEqual(self.client.get(f"/api/entreprise/membres/{membre_etranger.pk}/").status_code, 404)

        nouvel = get_user_model().objects.create_user(username="vendeur-api")
        ajout = self.client.post(
            "/api/entreprise/membres/",
            {"utilisateur_id": nouvel.pk, "role": AppartenanceEntreprise.VENDEUR},
            format="json",
        )
        self.assertEqual(ajout.status_code, 201, ajout.data)
        self.assertEqual(AppartenanceEntreprise.objects.get(utilisateur=nouvel).entreprise_id, self.entreprise.pk)
        spoof = self.client.post(
            "/api/entreprise/membres/",
            {"utilisateur_id": get_user_model().objects.create_user(username="autre-vendeur").pk, "role": AppartenanceEntreprise.VENDEUR, "entreprise_id": autre.pk},
            format="json",
        )
        self.assertEqual(spoof.status_code, 400)

        tentative = self.client.post(
            "/api/entreprise/membres/",
            {"utilisateur_id": nouvel.pk, "role": AppartenanceEntreprise.ADMINISTRATEUR},
            format="json",
        )
        self.assertEqual(tentative.status_code, 403)
        elevation = self.client.patch(
            f"/api/entreprise/membres/{self.admin_appartenance.pk}/",
            {"is_superuser": True, "role": AppartenanceEntreprise.VENDEUR},
            format="json",
        )
        self.assertEqual(elevation.status_code, 400)
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_superuser)

    def test_dernier_administrateur_ne_peut_pas_etre_desactive_ou_retrograde(self):
        retrogradation = self.client.patch(
            f"/api/entreprise/membres/{self.admin_appartenance.pk}/",
            {"role": AppartenanceEntreprise.GERANT},
            format="json",
        )
        self.assertEqual(retrogradation.status_code, 400)
        desactivation = self.client.patch(
            f"/api/entreprise/membres/{self.admin_appartenance.pk}/",
            {"active": False},
            format="json",
        )
        self.assertEqual(desactivation.status_code, 400)
        self.admin_appartenance.refresh_from_db()
        self.assertTrue(self.admin_appartenance.active)
        self.assertEqual(self.admin_appartenance.role, AppartenanceEntreprise.ADMINISTRATEUR)

    def test_plateforme_peut_transferer_le_role_apres_promotion_transactionnelle(self):
        second = get_user_model().objects.create_user(username="admin-second-promotion")
        membership = AppartenanceEntreprise.objects.create(
            utilisateur=second,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.GERANT,
        )
        self.creer_superadministrateur()
        tentative = self.client.patch(
            f"/api/plateforme/membres/{self.admin_appartenance.pk}/",
            {"role": AppartenanceEntreprise.GERANT},
            format="json",
        )
        self.assertEqual(tentative.status_code, 400)

        promotion = self.client.patch(
            f"/api/plateforme/membres/{membership.pk}/",
            {"role": AppartenanceEntreprise.ADMINISTRATEUR},
            format="json",
        )
        self.assertEqual(promotion.status_code, 200, promotion.data)
        transfert = self.client.patch(
            f"/api/plateforme/membres/{self.admin_appartenance.pk}/",
            {"role": AppartenanceEntreprise.GERANT},
            format="json",
        )
        self.assertEqual(transfert.status_code, 200, transfert.data)
        membership.refresh_from_db()
        self.assertEqual(membership.role, AppartenanceEntreprise.ADMINISTRATEUR)

    def test_plateforme_ne_peut_pas_desactiver_le_compte_du_dernier_admin(self):
        self.creer_superadministrateur()
        reponse = self.client.patch(
            f"/api/plateforme/utilisateurs/{self.admin.pk}/",
            {"is_active": False},
            format="json",
        )
        self.assertEqual(reponse.status_code, 400)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_admin_peut_quitter_son_role_si_un_autre_admin_actif_existe(self):
        autre_admin = get_user_model().objects.create_user(username="second-admin")
        AppartenanceEntreprise.objects.create(
            utilisateur=autre_admin,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )
        reponse = self.client.patch(
            f"/api/entreprise/membres/{self.admin_appartenance.pk}/",
            {"active": False},
            format="json",
        )
        self.assertEqual(reponse.status_code, 200, reponse.data)
        self.admin_appartenance.refresh_from_db()
        self.admin.refresh_from_db()
        self.assertFalse(self.admin_appartenance.active)
        self.assertTrue(self.admin.is_active)

    def test_profil_est_modifiable_par_son_proprietaire_sans_champs_de_privilege(self):
        reponse = self.client.patch(
            "/api/auth/profil/",
            {"first_name": "Awa", "email": "awa@example.test"},
            format="json",
        )
        self.assertEqual(reponse.status_code, 200, reponse.data)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.first_name, "Awa")
        self.assertEqual(self.admin.email, "awa@example.test")
        refuse = self.client.patch("/api/auth/profil/", {"is_superuser": True}, format="json")
        self.assertEqual(refuse.status_code, 400)
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_superuser)

    def test_vendeur_ne_peut_pas_gerer_les_membres_et_appartenance_revoquee_prend_effet(self):
        vendeur = get_user_model().objects.create_user(username="vendeur-gestion")
        appartenance = AppartenanceEntreprise.objects.create(
            utilisateur=vendeur,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.VENDEUR,
        )
        self.connecter(vendeur, self.entreprise)
        self.assertEqual(self.client.get("/api/entreprise/membres/").status_code, 403)

        self.connecter(self.admin, self.entreprise)
        reponse = self.client.patch(
            f"/api/entreprise/membres/{appartenance.pk}/",
            {"active": False},
            format="json",
        )
        self.assertEqual(reponse.status_code, 200, reponse.data)
        self.connecter(vendeur, self.entreprise)
        self.assertEqual(self.client.get("/api/clients/").status_code, 403)

    def test_endpoint_plateforme_refuse_utilisateur_non_authentifie(self):
        self.client.logout()
        self.assertIn(self.client.get("/api/plateforme/entreprises/").status_code, (401, 403))
