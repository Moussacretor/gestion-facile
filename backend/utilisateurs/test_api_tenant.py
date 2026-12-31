from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from achats.models import Achat
from articles.models import Article
from clients.models import Client
from fournisseurs.models import Fournisseur
from stocks.models import Inventaire, MouvementStock
from tresorerie.models import CompteTresorerie
from utilisateurs.api_test_helpers import ClientApiEntrepriseMixin
from utilisateurs.models import AppartenanceEntreprise, Entreprise
from utilisateurs.permissions import CLE_SESSION_ENTREPRISE
from ventes.models import Vente


class IsolationApiEntrepriseTests(ClientApiEntrepriseMixin, APITestCase):
    """Vérifie les périmètres HTTP avec deux tenants et les trois rôles."""

    def setUp(self):
        super().setUp()
        self.autre_entreprise = Entreprise.objects.create(nom="Entreprise étrangère")
        self.article_local = Article.objects.create(
            entreprise=self.entreprise, nom="Article local"
        )
        self.article_etranger = Article.objects.create(
            entreprise=self.autre_entreprise, nom="Article étranger"
        )
        self.client_local = Client.objects.create(
            entreprise=self.entreprise, nom="Client local"
        )
        self.client_etranger = Client.objects.create(
            entreprise=self.autre_entreprise, nom="Client étranger"
        )
        self.fournisseur_local = Fournisseur.objects.create(
            entreprise=self.entreprise, nom="Fournisseur local"
        )
        self.fournisseur_etranger = Fournisseur.objects.create(
            entreprise=self.autre_entreprise, nom="Fournisseur étranger"
        )
        self.inventaire_local = Inventaire.objects.create(
            entreprise=self.entreprise, nom="Inventaire local"
        )
        self.inventaire_etranger = Inventaire.objects.create(
            entreprise=self.autre_entreprise, nom="Inventaire étranger"
        )
        utilisateur_etranger = get_user_model().objects.create_user(
            username="createur-vente-etrangere", password="Secret-test-api-123!"
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=utilisateur_etranger,
            entreprise=self.autre_entreprise,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )
        self.vente_locale = Vente.objects.create(
            entreprise=self.entreprise, cree_par=self.utilisateur_api
        )
        self.vente_etrangere = Vente.objects.create(
            entreprise=self.autre_entreprise, cree_par=utilisateur_etranger
        )
        self.achat_local = Achat.objects.create(
            entreprise=self.entreprise, fournisseur=self.fournisseur_local
        )
        self.achat_etranger = Achat.objects.create(
            entreprise=self.autre_entreprise, fournisseur=self.fournisseur_etranger
        )
        self.compte_local = CompteTresorerie.objects.create(
            entreprise=self.entreprise,
            nom="Caisse locale",
            type_compte="CAISSE",
            solde_initial=Decimal("0"),
        )
        self.compte_etranger = CompteTresorerie.objects.create(
            entreprise=self.autre_entreprise,
            nom="Caisse étrangère",
            type_compte="BANQUE",
            solde_initial=Decimal("0"),
        )
        self.mouvement_local = MouvementStock.objects.create(
            article=self.article_local,
            type_mouvement="ENTREE",
            quantite=1,
            motif="Stock local",
        )
        self.mouvement_etranger = MouvementStock.objects.create(
            article=self.article_etranger,
            type_mouvement="ENTREE",
            quantite=1,
            motif="Stock étranger",
        )

        self.utilisateurs_roles = []
        for index, (role, _libelle) in enumerate(AppartenanceEntreprise.ROLES):
            utilisateur = get_user_model().objects.create_user(
                username=f"role-api-{index}", password="Secret-test-api-123!"
            )
            AppartenanceEntreprise.objects.create(
                utilisateur=utilisateur, entreprise=self.entreprise, role=role
            )
            self.utilisateurs_roles.append((utilisateur, role))

    def ouvrir_session(self, utilisateur, entreprise):
        self.client.force_login(utilisateur)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = entreprise.pk
        session.save()

    def test_anonyme_est_refuse_sur_les_endpoints_metier(self):
        self.client.logout()
        for chemin in ("/api/articles/", "/api/clients/", "/api/comptes-tresorerie/"):
            with self.subTest(chemin=chemin):
                self.assertGreaterEqual(self.client.get(chemin).status_code, 400)

    def test_listes_des_modeles_principaux_sont_limitees_au_tenant(self):
        chemins = (
            ("/api/articles/", self.article_local.pk, self.article_etranger.pk),
            ("/api/clients/", self.client_local.pk, self.client_etranger.pk),
            ("/api/fournisseurs/", self.fournisseur_local.pk, self.fournisseur_etranger.pk),
            ("/api/inventaires/", self.inventaire_local.pk, self.inventaire_etranger.pk),
            ("/api/ventes/", self.vente_locale.pk, self.vente_etrangere.pk),
            ("/api/achats/", self.achat_local.pk, self.achat_etranger.pk),
            ("/api/comptes-tresorerie/", self.compte_local.pk, self.compte_etranger.pk),
            ("/api/mouvements-stock/", self.mouvement_local.pk, self.mouvement_etranger.pk),
        )
        for chemin, id_local, id_etranger in chemins:
            with self.subTest(chemin=chemin):
                reponse = self.client.get(chemin)
                self.assertEqual(reponse.status_code, 200)
                ids = {ligne["id"] for ligne in reponse.data}
                self.assertIn(id_local, ids)
                self.assertNotIn(id_etranger, ids)

    def test_identifiant_etranger_ne_permet_ni_lecture_ni_modification(self):
        reponse = self.client.get(f"/api/articles/{self.article_etranger.pk}/")
        self.assertEqual(reponse.status_code, 404)
        modification = self.client.patch(
            f"/api/articles/{self.article_etranger.pk}/",
            {"nom": "Modification interdite"},
            format="json",
        )
        self.assertEqual(modification.status_code, 404)
        self.article_etranger.refresh_from_db()
        self.assertEqual(self.article_etranger.nom, "Article étranger")

    def test_creation_ignore_entreprise_envoyee_et_attribue_le_tenant_de_session(self):
        reponse = self.client.post(
            "/api/articles/",
            {
                "entreprise_id": self.autre_entreprise.pk,
                "nom": "Article créé côté serveur",
                "prix_vente": 100,
            },
            format="json",
        )
        self.assertEqual(reponse.status_code, 201)
        article = Article.objects.get(pk=reponse.data["id"])
        self.assertEqual(article.entreprise_id, self.entreprise.pk)

    def test_les_trois_roles_restent_dans_le_tenant_actif(self):
        for utilisateur, role in self.utilisateurs_roles:
            self.ouvrir_session(utilisateur, self.entreprise)
            with self.subTest(role=role):
                reponse = self.client.get("/api/articles/")
                self.assertEqual(reponse.status_code, 200)
                ids = {ligne["id"] for ligne in reponse.data}
                self.assertIn(self.article_local.pk, ids)
                self.assertNotIn(self.article_etranger.pk, ids)

                achats = self.client.get("/api/achats/")
                if role == AppartenanceEntreprise.VENDEUR:
                    self.assertEqual(achats.status_code, 403)
                else:
                    self.assertEqual(achats.status_code, 200)

