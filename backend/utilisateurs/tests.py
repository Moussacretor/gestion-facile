from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.cache import cache
from django.core.management import call_command, CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework.exceptions import PermissionDenied, ValidationError
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

from articles.models import Article
from .models import AppartenanceEntreprise, Entreprise
from .permissions import (
    CLE_SESSION_ENTREPRISE,
    EstSuperAdministrateurPlateforme,
    GestionMembresEntreprise,
    GestionPlateforme,
    PermissionEntreprise,
    valider_champs_privileges_plateforme,
    valider_role_attribuable,
)


class AuthentificationSessionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.utilisateur = get_user_model().objects.create_user(
            username="compte-session",
            password="MotDePasse-Solide-123!",
            first_name="Awa",
        )
        self.entreprise = Entreprise.objects.create(nom="Entreprise session")
        self.appartenance = AppartenanceEntreprise.objects.create(
            utilisateur=self.utilisateur,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.GERANT,
        )

    def obtenir_csrf(self):
        reponse = self.client.get("/api/auth/csrf/")
        self.assertEqual(reponse.status_code, 200)
        self.assertIn("csrf_token", reponse.data)
        return reponse.data["csrf_token"]

    def connecter(self, username="compte-session", password="MotDePasse-Solide-123!"):
        jeton = self.obtenir_csrf()
        return self.client.post(
            "/api/auth/connexion/",
            {"username": username, "password": password},
            format="json",
            HTTP_X_CSRFTOKEN=jeton,
        )

    def test_connexion_valide_ouvre_session_et_ne_renvoie_pas_de_mot_de_passe(self):
        reponse = self.connecter()

        self.assertEqual(reponse.status_code, 200)
        self.assertTrue(self.client.session.get("_auth_user_id"))
        self.assertEqual(reponse.data["username"], "compte-session")
        self.assertEqual(len(reponse.data["appartenances"]), 1)
        self.assertNotIn("password", reponse.data)
        self.assertNotIn("mot_de_passe", reponse.data)
        self.assertTrue(self.client.cookies["sessionid"].get("httponly"))

    def test_connexion_invalide_et_compte_desactive_sont_refuses(self):
        invalide = self.connecter(password="mauvais-secret")
        self.assertEqual(invalide.status_code, 401)

        self.utilisateur.is_active = False
        self.utilisateur.save(update_fields=["is_active"])
        desactive = self.connecter()
        self.assertEqual(desactive.status_code, 401)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_connexion_exige_un_jeton_csrf_valide(self):
        reponse = self.client.post(
            "/api/auth/connexion/",
            {"username": "compte-session", "password": "MotDePasse-Solide-123!"},
            format="json",
        )
        self.assertEqual(reponse.status_code, 403)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_identite_selection_entreprise_et_deconnexion_utilisent_la_session(self):
        connexion = self.connecter()
        self.assertEqual(connexion.status_code, 200)

        selection = self.client.post(
            "/api/auth/entreprise-active/",
            {"entreprise_id": self.entreprise.pk},
            format="json",
            HTTP_X_CSRFTOKEN=self.obtenir_csrf(),
        )
        self.assertEqual(selection.status_code, 200)
        self.assertEqual(
            self.client.session[CLE_SESSION_ENTREPRISE], self.entreprise.pk
        )

        identite = self.client.get("/api/auth/identite/")
        self.assertEqual(identite.status_code, 200)
        self.assertEqual(identite.data["entreprise_active"]["entreprise_id"], self.entreprise.pk)

        sans_csrf = self.client.post("/api/auth/deconnexion/", {}, format="json")
        self.assertEqual(sans_csrf.status_code, 403)

        deconnexion = self.client.post(
            "/api/auth/deconnexion/",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=self.obtenir_csrf(),
        )
        self.assertEqual(deconnexion.status_code, 204)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_identite_invalide_le_contexte_apres_retrait_appartenance(self):
        self.assertEqual(self.connecter().status_code, 200)
        self.assertEqual(self.client.post(
            "/api/auth/entreprise-active/",
            {"entreprise_id": self.entreprise.pk},
            format="json",
            HTTP_X_CSRFTOKEN=self.obtenir_csrf(),
        ).status_code, 200)

        self.appartenance.active = False
        self.appartenance.save(update_fields=["active"])
        identite = self.client.get("/api/auth/identite/")

        self.assertEqual(identite.status_code, 200)
        self.assertIsNone(identite.data["entreprise_active"])
        self.assertNotIn(CLE_SESSION_ENTREPRISE, self.client.session)

    def test_entreprise_inexistante_ou_sans_appartenance_ne_peut_pas_etre_selectionnee(self):
        self.assertEqual(self.connecter().status_code, 200)
        autre_entreprise = Entreprise.objects.create(nom="Entreprise étrangère")
        for identifiant in (autre_entreprise.pk, 999999, "incorrect"):
            with self.subTest(entreprise_id=identifiant):
                reponse = self.client.post(
                    "/api/auth/entreprise-active/",
                    {"entreprise_id": identifiant},
                    format="json",
                    HTTP_X_CSRFTOKEN=self.obtenir_csrf(),
                )
                self.assertEqual(reponse.status_code, 403 if isinstance(identifiant, int) else 400)

    def test_changement_mot_de_passe_verifie_ancien_secret_et_garde_la_session(self):
        self.assertEqual(self.connecter().status_code, 200)
        mauvais = self.client.post(
            "/api/auth/mot-de-passe/",
            {"ancien_mot_de_passe": "incorrect", "nouveau_mot_de_passe": "Nouveau-Mot-123!"},
            format="json",
            HTTP_X_CSRFTOKEN=self.obtenir_csrf(),
        )
        self.assertEqual(mauvais.status_code, 400)

        changement = self.client.post(
            "/api/auth/mot-de-passe/",
            {
                "ancien_mot_de_passe": "MotDePasse-Solide-123!",
                "nouveau_mot_de_passe": "Nouveau-Mot-De-Passe-456!",
            },
            format="json",
            HTTP_X_CSRFTOKEN=self.obtenir_csrf(),
        )
        self.assertEqual(changement.status_code, 200)
        self.assertTrue(self.client.session.get("_auth_user_id"))
        self.utilisateur.refresh_from_db()
        self.assertTrue(self.utilisateur.check_password("Nouveau-Mot-De-Passe-456!"))
        self.assertNotIn("password", changement.data)

    def test_compte_sans_appartenance_ne_peut_pas_ouvrir_un_espace_entreprise(self):
        self.appartenance.delete()
        self.assertEqual(self.connecter().status_code, 200)
        reponse = self.client.post(
            "/api/auth/entreprise-active/",
            {"entreprise_id": self.entreprise.pk},
            format="json",
            HTTP_X_CSRFTOKEN=self.obtenir_csrf(),
        )
        self.assertEqual(reponse.status_code, 403)

    def test_espace_plateforme_est_separe_et_reserve_aux_superadministrateurs(self):
        self.assertEqual(self.connecter().status_code, 200)
        refuse = self.client.get("/api/plateforme/session/")
        self.assertEqual(refuse.status_code, 403)

        superadmin = get_user_model().objects.create_superuser(
            username="admin-plateforme-session",
            password="MotDePasse-Super-123!",
        )
        super_client = APIClient(enforce_csrf_checks=True)
        jeton = super_client.get("/api/auth/csrf/").data["csrf_token"]
        connexion = super_client.post(
            "/api/auth/connexion/",
            {"username": superadmin.username, "password": "MotDePasse-Super-123!"},
            format="json",
            HTTP_X_CSRFTOKEN=jeton,
        )
        self.assertTrue(connexion.data["superadministrateur_plateforme"])
        self.assertEqual(super_client.get("/api/plateforme/session/").status_code, 200)

        # Le statut plateforme seul ne crée pas de droit implicite sur une entreprise.
        jeton = super_client.get("/api/auth/csrf/").data["csrf_token"]
        selection = super_client.post(
            "/api/auth/entreprise-active/",
            {"entreprise_id": self.entreprise.pk},
            format="json",
            HTTP_X_CSRFTOKEN=jeton,
        )
        self.assertEqual(selection.status_code, 403)

    def test_limitation_des_tentatives_de_connexion(self):
        for _ in range(5):
            reponse = self.connecter(password="mauvais-secret")
            self.assertEqual(reponse.status_code, 401)

        limite = self.connecter(password="mauvais-secret")
        self.assertEqual(limite.status_code, 429)

    def test_configuration_session_csrf_et_cors_utilise_des_cookies_securises(self):
        from django.conf import settings

        self.assertIn(
            "rest_framework.authentication.SessionAuthentication",
            settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"],
        )
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)
        self.assertTrue(settings.CSRF_COOKIE_HTTPONLY)
        self.assertTrue(settings.CORS_ALLOW_CREDENTIALS)


class EntrepriseModelTests(TestCase):
    def setUp(self):
        self.utilisateur = get_user_model().objects.create_user(
            username="membre-test",
            password="MotDePasse-Test-123!",
        )
        self.entreprise = Entreprise.objects.create(nom="Entreprise de test")

    def test_un_utilisateur_peut_avoir_des_roles_distincts_par_entreprise(self):
        autre_entreprise = Entreprise.objects.create(nom="Autre entreprise")
        premiere = AppartenanceEntreprise.objects.create(
            utilisateur=self.utilisateur,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.GERANT,
        )
        seconde = AppartenanceEntreprise.objects.create(
            utilisateur=self.utilisateur,
            entreprise=autre_entreprise,
            role=AppartenanceEntreprise.VENDEUR,
        )

        self.assertEqual(premiere.role, "GERANT")
        self.assertEqual(seconde.role, "VENDEUR")
        self.assertEqual(self.utilisateur.appartenances_entreprise.count(), 2)

    def test_une_seule_appartenance_par_utilisateur_et_entreprise(self):
        AppartenanceEntreprise.objects.create(
            utilisateur=self.utilisateur,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )

        # L'unicité est protégée en base pour éviter les rôles concurrents.
        with self.assertRaises(IntegrityError), transaction.atomic():
            AppartenanceEntreprise.objects.create(
                utilisateur=self.utilisateur,
                entreprise=self.entreprise,
                role=AppartenanceEntreprise.VENDEUR,
            )

    def test_la_desactivation_ne_supprime_pas_les_donnees_ni_l_appartenance(self):
        appartenance = AppartenanceEntreprise.objects.create(
            utilisateur=self.utilisateur,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )

        self.entreprise.active = False
        self.entreprise.save(update_fields=["active", "date_modification"])

        self.assertFalse(self.entreprise.active)
        self.assertTrue(Entreprise.objects.filter(pk=self.entreprise.pk).exists())
        self.assertTrue(AppartenanceEntreprise.objects.filter(pk=appartenance.pk).exists())

    def test_superadministrateur_django_n_exige_pas_d_appartenance(self):
        superadministrateur = get_user_model().objects.create_superuser(
            username="superplateforme",
            password="MotDePasse-Super-123!",
        )

        self.assertTrue(superadministrateur.is_superuser)
        self.assertFalse(superadministrateur.appartenances_entreprise.exists())


class PermissionsEntrepriseTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(username="admin-tenant")
        self.gerant = user_model.objects.create_user(username="gerant-tenant")
        self.vendeur = user_model.objects.create_user(username="vendeur-tenant")
        self.sans_role = user_model.objects.create_user(username="sans-role")
        self.superadmin = user_model.objects.create_superuser(
            username="super-plateforme",
            password="MotDePasse-Super-123!",
        )
        self.entreprise = Entreprise.objects.create(nom="Entreprise active")
        for utilisateur, role in (
            (self.admin, AppartenanceEntreprise.ADMINISTRATEUR),
            (self.gerant, AppartenanceEntreprise.GERANT),
            (self.vendeur, AppartenanceEntreprise.VENDEUR),
        ):
            AppartenanceEntreprise.objects.create(
                utilisateur=utilisateur,
                entreprise=self.entreprise,
                role=role,
            )

    def requete(self, utilisateur, entreprise_id=None):
        session = {}
        if entreprise_id is not None:
            session[CLE_SESSION_ENTREPRISE] = entreprise_id
        return SimpleNamespace(user=utilisateur, session=session)

    @staticmethod
    def vue(module, action):
        return SimpleNamespace(basename=module, action=action)

    def test_administrateur_et_gerant_ont_les_droits_commerciaux_et_financiers(self):
        permission = PermissionEntreprise()
        for utilisateur in (self.admin, self.gerant):
            for module, action in (
                ("article", "destroy"),
                ("inventaire", "valider"),
                ("achat", "create"),
                ("mouvement-tresorerie", "annuler"),
            ):
                with self.subTest(utilisateur=utilisateur.username, module=module, action=action):
                    self.assertTrue(permission.has_permission(
                        self.requete(utilisateur, self.entreprise.pk),
                        self.vue(module, action),
                    ))

    def test_gerant_ne_peut_pas_gerer_les_membres(self):
        permission = GestionMembresEntreprise()
        self.assertFalse(permission.has_permission(
            self.requete(self.gerant, self.entreprise.pk), self.vue("membre", "list")
        ))

    def test_vendeur_est_limite_aux_articles_stocks_clients_et_ventes(self):
        permission = PermissionEntreprise()
        droits_autorises = (
            ("article", "retrieve"),
            ("mouvement-stock", "list"),
            ("client", "create"),
            ("client", "partial_update"),
            ("vente", "create"),
            ("vente", "paiement"),
        )
        droits_refuses = (
            ("article", "update"),
            ("mouvement-stock", "create"),
            ("inventaire", "list"),
            ("achat", "list"),
            ("fournisseur", "list"),
            ("compte-tresorerie", "list"),
            ("client", "destroy"),
        )
        for module, action in droits_autorises:
            with self.subTest(module=module, action=action):
                self.assertTrue(permission.has_permission(
                    self.requete(self.vendeur, self.entreprise.pk),
                    self.vue(module, action),
                ))
        for module, action in droits_refuses:
            with self.subTest(module=module, action=action):
                self.assertFalse(permission.has_permission(
                    self.requete(self.vendeur, self.entreprise.pk),
                    self.vue(module, action),
                ))

    def test_absence_appartenance_active_ou_entreprise_active_refuse_tout_acces(self):
        permission = PermissionEntreprise()
        vue = self.vue("article", "list")
        self.assertFalse(permission.has_permission(self.requete(self.sans_role, self.entreprise.pk), vue))
        self.assertFalse(permission.has_permission(self.requete(self.vendeur), vue))

        appartenance = self.vendeur.appartenances_entreprise.get()
        appartenance.active = False
        appartenance.save(update_fields=["active"])
        self.assertFalse(permission.has_permission(self.requete(self.vendeur, self.entreprise.pk), vue))

        appartenance.active = True
        appartenance.save(update_fields=["active"])
        self.entreprise.active = False
        self.entreprise.save(update_fields=["active"])
        self.assertFalse(permission.has_permission(self.requete(self.vendeur, self.entreprise.pk), vue))

    def test_superadministrateur_est_independant_des_permissions_d_entreprise(self):
        requete = self.requete(self.superadmin)
        self.assertTrue(EstSuperAdministrateurPlateforme().has_permission(requete, self.vue("plateforme", "list")))
        self.assertTrue(GestionPlateforme().has_permission(requete, self.vue("entreprise", "create")))
        self.assertTrue(GestionMembresEntreprise().has_permission(requete, self.vue("membre", "create")))
        self.assertFalse(PermissionEntreprise().has_permission(requete, self.vue("article", "list")))

    def test_un_vendeur_ne_peut_acceder_qu_a_une_vente_dont_il_est_auteur(self):
        permission = PermissionEntreprise()
        vue = self.vue("vente", "retrieve")
        requete = self.requete(self.vendeur, self.entreprise.pk)
        vente_propre = SimpleNamespace(entreprise_id=self.entreprise.pk, cree_par_id=self.vendeur.pk)
        vente_autre = SimpleNamespace(entreprise_id=self.entreprise.pk, cree_par_id=self.gerant.pk)

        self.assertTrue(permission.has_object_permission(requete, vue, vente_propre))
        self.assertFalse(permission.has_object_permission(requete, vue, vente_autre))

    def test_admin_entreprise_ne_peut_pas_attribuer_role_admin_entreprise(self):
        self.assertEqual(
            valider_role_attribuable("GERANT", self.admin, self.entreprise), "GERANT"
        )
        self.assertEqual(
            valider_role_attribuable("VENDEUR", self.admin, self.entreprise), "VENDEUR"
        )
        with self.assertRaises(PermissionDenied):
            valider_role_attribuable("ADMINISTRATEUR", self.admin, self.entreprise)
        with self.assertRaises(PermissionDenied):
            valider_role_attribuable("VENDEUR", self.gerant, self.entreprise)
        self.assertEqual(
            valider_role_attribuable("ADMINISTRATEUR", self.superadmin, self.entreprise),
            "ADMINISTRATEUR",
        )

    def test_champs_superuser_et_staff_sont_refuses_depuis_api_membre(self):
        for champ in ("is_staff", "is_superuser", "role_plateforme"):
            with self.subTest(champ=champ), self.assertRaises(ValidationError):
                valider_champs_privileges_plateforme({champ: True})

        donnees_autorisees = {"first_name": "Awa"}
        self.assertEqual(valider_champs_privileges_plateforme(donnees_autorisees), donnees_autorisees)


class InitialisationEntrepriseTests(TestCase):
    commande = "initialiser_entreprise_principale"

    def setUp(self):
        self.superadmin = get_user_model().objects.create_superuser(
            username="moussapoudiougo",
            password="Secret-Superadmin-2026!",
        )

    def test_simulation_ne_cree_aucun_enregistrement_et_ne_demande_pas_de_secret(self):
        sortie = StringIO()

        with patch(
            "utilisateurs.management.commands.initialiser_entreprise_principale.getpass",
            side_effect=AssertionError("La simulation ne doit pas demander de mot de passe."),
        ):
            call_command(self.commande, dry_run=True, stdout=sortie)

        self.assertIn("Simulation terminée", sortie.getvalue())
        self.assertFalse(Entreprise.objects.exists())
        self.assertFalse(get_user_model().objects.filter(username="admin").exists())

    def test_initialisation_reelle_est_transactionnelle_et_relancable(self):
        secret = "Xof-Initialisation-2026!!Secure"
        with patch(
            "utilisateurs.management.commands.initialiser_entreprise_principale.getpass",
            side_effect=[secret, secret],
        ) as saisie:
            call_command(self.commande, stdout=StringIO())
        saisie.assert_called()

        entreprise = Entreprise.objects.get()
        utilisateur = get_user_model().objects.get(username="admin")
        appartenance = AppartenanceEntreprise.objects.get(utilisateur=utilisateur)
        self.assertEqual(entreprise.nom, "Gestion Facile – Entreprise principale")
        self.assertTrue(entreprise.active)
        self.assertEqual(entreprise.devise, "XOF")
        self.assertTrue(utilisateur.check_password(secret))
        self.assertFalse(utilisateur.is_staff)
        self.assertFalse(utilisateur.is_superuser)
        self.assertEqual(appartenance.role, AppartenanceEntreprise.ADMINISTRATEUR)
        self.assertTrue(appartenance.active)

        # Une seconde exécution cohérente ne recrée rien et ne redemande pas le secret.
        with patch(
            "utilisateurs.management.commands.initialiser_entreprise_principale.getpass",
            side_effect=AssertionError("Le mot de passe existant ne doit pas être redemandé."),
        ):
            call_command(self.commande, stdout=StringIO())
        self.assertEqual(Entreprise.objects.count(), 1)
        self.assertEqual(get_user_model().objects.filter(username="admin").count(), 1)
        self.assertEqual(AppartenanceEntreprise.objects.filter(utilisateur=utilisateur).count(), 1)

    def test_simulation_du_rattachement_historique_ne_modifie_pas_les_donnees(self):
        article = Article.objects.create(nom="Article historique non rattaché")
        sortie = StringIO()

        call_command(
            self.commande,
            dry_run=True,
            rattacher_historique=True,
            stdout=sortie,
        )

        article.refresh_from_db()
        self.assertIsNone(article.entreprise_id)
        self.assertIn("articles.Article : 1", sortie.getvalue())
        self.assertFalse(Entreprise.objects.exists())

    def test_etat_ambigu_est_refuse_sans_modifier_les_comptes(self):
        get_user_model().objects.create_user(
            username="admin",
            password="Secret-Compte-Existant-2026!",
            is_staff=False,
            is_superuser=False,
        )

        with self.assertRaises(CommandError):
            call_command(self.commande, dry_run=True, stdout=StringIO())

        self.assertFalse(Entreprise.objects.exists())
        self.assertEqual(get_user_model().objects.filter(username="admin").count(), 1)

    def test_devise_non_prise_en_charge_est_refusee(self):
        entreprise = Entreprise(nom="Entreprise devise invalide", devise="USD")
        with self.assertRaises(DjangoValidationError):
            entreprise.full_clean()
