from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from achats.models import Achat, LigneAchat
from fournisseurs.models import Fournisseur
from stocks.models import Inventaire, LigneInventaire
from utilisateurs.api_test_helpers import EntrepriseAPITestCase
from utilisateurs.models import AppartenanceEntreprise, Entreprise
from utilisateurs.permissions import CLE_SESSION_ENTREPRISE
from ventes.models import LigneVente, Vente

from articles.models import Article
from stocks.models import MouvementStock


class ArticleApiTests(EntrepriseAPITestCase):
    def test_creation_et_modification_article(self):
        creation = self.client.post("/api/articles/", {
            "nom": "Riz local",
            "unite": "sac",
            "prix_vente": 17500,
            "cout_achat_initial": 14000,
            "stock_minimum": 3,
        }, format="json")
        self.assertEqual(creation.status_code, 201)
        self.assertTrue(creation.data["reference"].startswith("ART-"))

        modification = self.client.patch(
            f"/api/articles/{creation.data['id']}/",
            {"nom": "Riz local premium", "prix_vente": 18000},
            format="json",
        )
        self.assertEqual(modification.status_code, 200)
        self.assertEqual(modification.data["nom"], "Riz local premium")
        self.assertEqual(modification.data["prix_vente"], 18000)

    def test_suppression_article_sans_mouvement(self):
        article = Article.objects.create(entreprise=self.entreprise, nom="Article supprimable")
        reponse = self.client.delete(f"/api/articles/{article.pk}/")
        self.assertEqual(reponse.status_code, 204)
        self.assertFalse(Article.objects.filter(pk=article.pk).exists())

    def test_suppression_article_utilise_est_refusee_proprement(self):
        """Un article référencé par le journal ne doit pas provoquer une erreur 500."""
        article = Article.objects.create(entreprise=self.entreprise, nom="Article avec historique")
        MouvementStock.objects.create(
            article=article, type_mouvement="ENTREE", quantite=4, motif="Stock initial"
        )

        reponse = self.client.delete(f"/api/articles/{article.pk}/")

        self.assertIn(reponse.status_code, (400, 409))
        self.assertTrue(Article.objects.filter(pk=article.pk).exists())


class ArticleMultiEntrepriseTests(EntrepriseAPITestCase):
    """Couvre le cloisonnement, les références tenantées et l'historique métier."""

    def setUp(self):
        super().setUp()
        self.entreprise_etrangere = Entreprise.objects.create(
            nom="Entreprise étrangère articles"
        )
        self.article_local = Article.objects.create(
            entreprise=self.entreprise,
            nom="Farine locale",
            reference="REF-ISO-001",
        )
        self.article_etranger = Article.objects.create(
            entreprise=self.entreprise_etrangere,
            nom="Farine étrangère",
            reference="REF-ISO-002",
        )

    def test_creation_dans_deux_entreprises_ignore_entreprise_forgee(self):
        reponse_locale = self.client.post("/api/articles/", {
            "nom": "Article entreprise active",
            "entreprise_id": self.entreprise_etrangere.pk,
        }, format="json")

        utilisateur_etranger = get_user_model().objects.create_user(
            username="admin-articles-etranger",
            password="Secret-article-test-123!",
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=utilisateur_etranger,
            entreprise=self.entreprise_etrangere,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )
        autre_client = APIClient()
        autre_client.force_login(utilisateur_etranger)
        session = autre_client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise_etrangere.pk
        session.save()
        reponse_etrangere = autre_client.post("/api/articles/", {
            "nom": "Article autre entreprise",
        }, format="json")

        self.assertEqual(reponse_locale.status_code, 201)
        self.assertEqual(reponse_etrangere.status_code, 201)
        self.assertEqual(
            Article.objects.get(pk=reponse_locale.data["id"]).entreprise_id,
            self.entreprise.pk,
        )
        self.assertEqual(
            Article.objects.get(pk=reponse_etrangere.data["id"]).entreprise_id,
            self.entreprise_etrangere.pk,
        )

    def test_articles_etrangers_sont_absents_des_listes_et_actions_par_identifiant(self):
        liste = self.client.get("/api/articles/")
        detail = self.client.get(f"/api/articles/{self.article_etranger.pk}/")
        modification = self.client.patch(
            f"/api/articles/{self.article_etranger.pk}/",
            {"nom": "Modification étrangère"},
            format="json",
        )
        suppression = self.client.delete(
            f"/api/articles/{self.article_etranger.pk}/"
        )

        self.assertEqual(liste.status_code, 200)
        ids = {article["id"] for article in liste.data}
        self.assertIn(self.article_local.pk, ids)
        self.assertNotIn(self.article_etranger.pk, ids)
        self.assertEqual(detail.status_code, 404)
        self.assertEqual(modification.status_code, 404)
        self.assertEqual(suppression.status_code, 404)
        self.article_etranger.refresh_from_db()
        self.assertEqual(self.article_etranger.nom, "Farine étrangère")

    def test_recherche_articles_reste_dans_l_entreprise_active(self):
        article_local = Article.objects.create(
            entreprise=self.entreprise,
            nom="Céréales Kanu",
        )
        article_etranger = Article.objects.create(
            entreprise=self.entreprise_etrangere,
            nom="Céréales Kanu",
        )

        reponse = self.client.get("/api/articles/?search=Kanu")

        self.assertEqual(reponse.status_code, 200)
        ids = {article["id"] for article in reponse.data}
        self.assertEqual(ids, {article_local.pk})
        self.assertNotIn(article_etranger.pk, ids)

    def test_reference_identique_autorisee_entre_entreprises_et_refusee_dans_un_tenant(self):
        reference_partagee = "REF-MEME-001"
        premier = Article.objects.create(
            entreprise=self.entreprise,
            nom="Référence locale",
            reference=reference_partagee,
        )
        second = Article.objects.create(
            entreprise=self.entreprise_etrangere,
            nom="Même référence autre entreprise",
            reference=reference_partagee,
        )

        self.assertNotEqual(premier.entreprise_id, second.entreprise_id)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Article.objects.create(
                    entreprise=self.entreprise,
                    nom="Doublon interdit",
                    reference=reference_partagee,
                )

    def test_vendeur_peut_lire_mais_ne_peut_pas_modifier_un_article(self):
        vendeur = get_user_model().objects.create_user(
            username="vendeur-articles-test",
            password="Secret-article-test-123!",
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=vendeur,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.VENDEUR,
        )
        self.client.force_login(vendeur)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
        session.save()

        lecture = self.client.get(f"/api/articles/{self.article_local.pk}/")
        modification = self.client.patch(
            f"/api/articles/{self.article_local.pk}/",
            {"nom": "Modification vendeur interdite"},
            format="json",
        )

        self.assertEqual(lecture.status_code, 200)
        self.assertEqual(modification.status_code, 403)
        self.article_local.refresh_from_db()
        self.assertEqual(self.article_local.nom, "Farine locale")

    def test_article_reference_par_vente_achat_stock_et_inventaire_est_protege(self):
        vente = Vente.objects.create(
            entreprise=self.entreprise,
            cree_par=self.utilisateur_api,
        )
        ligne_vente = LigneVente.objects.create(
            vente=vente,
            article=self.article_local,
            quantite=1,
            prix_unitaire=100,
        )
        fournisseur = Fournisseur.objects.create(
            entreprise=self.entreprise,
            nom="Fournisseur article historique",
        )
        achat = Achat.objects.create(
            entreprise=self.entreprise,
            fournisseur=fournisseur,
        )
        ligne_achat = LigneAchat.objects.create(
            achat=achat,
            article=self.article_local,
            quantite=1,
            prix_unitaire=80,
        )
        mouvement = MouvementStock.objects.create(
            article=self.article_local,
            type_mouvement="ENTREE",
            quantite=1,
            motif="Réception historique",
        )
        inventaire = Inventaire.objects.create(
            entreprise=self.entreprise,
            nom="Inventaire historique article",
        )
        ligne_inventaire = LigneInventaire.objects.create(
            inventaire=inventaire,
            article=self.article_local,
            stock_theorique=1,
        )

        reponse = self.client.delete(f"/api/articles/{self.article_local.pk}/")

        self.assertIn(reponse.status_code, (400, 409))
        self.assertTrue(Article.objects.filter(pk=self.article_local.pk).exists())
        self.assertTrue(LigneVente.objects.filter(pk=ligne_vente.pk).exists())
        self.assertTrue(LigneAchat.objects.filter(pk=ligne_achat.pk).exists())
        self.assertTrue(MouvementStock.objects.filter(pk=mouvement.pk).exists())
        self.assertTrue(LigneInventaire.objects.filter(pk=ligne_inventaire.pk).exists())
