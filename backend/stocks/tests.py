from utilisateurs.api_test_helpers import EntrepriseAPITestCase
from django.contrib.auth import get_user_model
from utilisateurs.models import AppartenanceEntreprise, Entreprise
from utilisateurs.permissions import CLE_SESSION_ENTREPRISE

from articles.models import Article
from stocks.models import Inventaire, LigneInventaire, MouvementStock


class MouvementStockApiTests(EntrepriseAPITestCase):
    def setUp(self):
        super().setUp()
        self.article = Article.objects.create(entreprise=self.entreprise, nom="Farine", stock_minimum=2)

    def creer_mouvement(self, type_mouvement, quantite):
        return self.client.post("/api/mouvements-stock/", {
            "article": self.article.pk,
            "type_mouvement": type_mouvement,
            "quantite": quantite,
            "motif": "Test de mouvement",
        }, format="json")

    def test_entree_et_sortie_maintiennent_le_stock_calcule(self):
        self.assertEqual(self.creer_mouvement("ENTREE", 12).status_code, 201)
        self.assertEqual(self.creer_mouvement("SORTIE", 5).status_code, 201)

        self.article.refresh_from_db()
        self.assertEqual(self.article.stock_disponible, 7)
        self.assertEqual(
            MouvementStock.objects.filter(article=self.article).count(), 2
        )

    def test_sortie_superieure_au_stock_est_refusee_sans_ecriture(self):
        self.creer_mouvement("ENTREE", 3)
        reponse = self.creer_mouvement("SORTIE", 4)

        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(MouvementStock.objects.filter(article=self.article).count(), 1)
        self.assertEqual(self.article.stock_disponible, 3)

    def test_quantite_nulle_ou_negative_est_refusee(self):
        for quantite in (0, -1):
            with self.subTest(quantite=quantite):
                reponse = self.creer_mouvement("ENTREE", quantite)
                self.assertEqual(reponse.status_code, 400)
        self.assertEqual(MouvementStock.objects.count(), 0)

    def test_article_inexistant_est_refuse(self):
        reponse = self.client.post("/api/mouvements-stock/", {
            "article": 999999,
            "type_mouvement": "ENTREE",
            "quantite": 1,
        }, format="json")
        self.assertEqual(reponse.status_code, 400)

    def test_mouvement_historique_ne_peut_pas_etre_modifie_ou_supprime(self):
        creation = self.creer_mouvement("ENTREE", 4)
        mouvement_id = creation.data["id"]

        modification = self.client.patch(
            f"/api/mouvements-stock/{mouvement_id}/",
            {"quantite": 9},
            format="json",
        )
        suppression = self.client.delete(f"/api/mouvements-stock/{mouvement_id}/")

        self.assertIn(modification.status_code, (403, 405))
        self.assertIn(suppression.status_code, (403, 405))
        self.assertEqual(MouvementStock.objects.get(pk=mouvement_id).quantite, 4)


class InventaireApiTests(EntrepriseAPITestCase):
    def setUp(self):
        super().setUp()
        self.article = Article.objects.create(entreprise=self.entreprise, nom="Savon")
        MouvementStock.objects.create(
            article=self.article, type_mouvement="ENTREE", quantite=10, motif="Réception"
        )

    def test_validation_inventaire_applique_ecart_une_seule_fois(self):
        creation = self.client.post(
            "/api/inventaires/", {"nom": "Inventaire mensuel"}, format="json"
        )
        self.assertEqual(creation.status_code, 201)
        ligne = creation.data["lignes"][0]
        self.assertEqual(ligne["stock_theorique"], 10)

        modification = self.client.patch(
            f"/api/lignes-inventaire/{ligne['id']}/",
            {"quantite_comptee": 7},
            format="json",
        )
        self.assertEqual(modification.status_code, 200)
        self.assertEqual(modification.data["ecart"], -3)

        validation = self.client.post(
            f"/api/inventaires/{creation.data['id']}/valider/", {}, format="json"
        )
        self.assertEqual(validation.status_code, 200)
        self.assertEqual(validation.data["inventaire"]["statut"], "VALIDE")
        self.assertEqual(self.article.stock_disponible, 7)
        # Une seule écriture d'écart doit matérialiser le comptage dans le journal.
        self.assertEqual(
            MouvementStock.objects.filter(
                article=self.article, motif__startswith="Correction inventaire"
            ).count(), 1
        )

        seconde_validation = self.client.post(
            f"/api/inventaires/{creation.data['id']}/valider/", {}, format="json"
        )
        self.assertEqual(seconde_validation.status_code, 400)
        self.assertEqual(self.article.stock_disponible, 7)

        modification_apres_validation = self.client.patch(
            f"/api/lignes-inventaire/{ligne['id']}/",
            {"quantite_comptee": 9},
            format="json",
        )
        self.assertEqual(modification_apres_validation.status_code, 400)
        self.assertEqual(
            LigneInventaire.objects.get(pk=ligne["id"]).quantite_comptee,
            7,
        )

    def test_inventaire_incomplet_ne_modifie_pas_le_stock(self):
        creation = self.client.post(
            "/api/inventaires/", {"nom": "Inventaire incomplet"}, format="json"
        )
        reponse = self.client.post(
            f"/api/inventaires/{creation.data['id']}/valider/", {}, format="json"
        )
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(self.article.stock_disponible, 10)

    def test_mouvement_apres_creation_invalide_la_photo_de_stock(self):
        creation = self.client.post(
            "/api/inventaires/", {"nom": "Inventaire à vérifier"}, format="json"
        )
        ligne = creation.data["lignes"][0]
        self.client.patch(
            f"/api/lignes-inventaire/{ligne['id']}/",
            {"quantite_comptee": 10},
            format="json",
        )
        MouvementStock.objects.create(
            article=self.article, type_mouvement="ENTREE", quantite=2, motif="Réception tardive"
        )

        reponse = self.client.post(
            f"/api/inventaires/{creation.data['id']}/valider/", {}, format="json"
        )
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(self.article.stock_disponible, 12)


class IsolationStocksInventairesTests(EntrepriseAPITestCase):
    """Couvre l'étanchéité et l'atomicité des opérations de stock."""

    def setUp(self):
        super().setUp()
        self.entreprise_etrangere = Entreprise.objects.create(
            nom="Entreprise stock étrangère"
        )
        self.article_local = Article.objects.create(
            entreprise=self.entreprise, nom="Article local"
        )
        self.article_etranger = Article.objects.create(
            entreprise=self.entreprise_etrangere, nom="Article étranger"
        )

    def ouvrir_session(self, utilisateur, entreprise=None):
        self.client.force_login(utilisateur)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = (entreprise or self.entreprise).pk
        session.save()

    def test_anonyme_ne_peut_pas_lire_les_stocks_ni_les_inventaires(self):
        self.client.logout()
        for chemin in ("/api/mouvements-stock/", "/api/inventaires/"):
            with self.subTest(chemin=chemin):
                self.assertGreaterEqual(self.client.get(chemin).status_code, 400)

    def test_roles_administrateur_gerant_et_vendeur_sont_appliques(self):
        for index, role in enumerate((
            AppartenanceEntreprise.ADMINISTRATEUR,
            AppartenanceEntreprise.GERANT,
            AppartenanceEntreprise.VENDEUR,
        )):
            utilisateur = get_user_model().objects.create_user(
                username=f"stock-role-{index}", password="Secret-stock-123!"
            )
            AppartenanceEntreprise.objects.create(
                utilisateur=utilisateur, entreprise=self.entreprise, role=role
            )
            self.ouvrir_session(utilisateur)
            with self.subTest(role=role):
                self.assertEqual(self.client.get("/api/mouvements-stock/").status_code, 200)
                inventaires = self.client.get("/api/inventaires/")
                if role == AppartenanceEntreprise.VENDEUR:
                    self.assertEqual(inventaires.status_code, 403)
                else:
                    self.assertEqual(inventaires.status_code, 200)

    def test_inventaire_etranger_retourne_404_sans_toucher_au_stock(self):
        inventaire = Inventaire.objects.create(
            entreprise=self.entreprise_etrangere, nom="Inventaire étranger"
        )
        ligne = LigneInventaire.objects.create(
            inventaire=inventaire,
            article=self.article_etranger,
            stock_theorique=0,
            quantite_comptee=5,
        )

        avant = self.article_etranger.stock_disponible
        reponse = self.client.post(
            f"/api/inventaires/{inventaire.pk}/valider/", {}, format="json"
        )

        self.assertEqual(reponse.status_code, 404)
        inventaire.refresh_from_db()
        self.assertEqual(inventaire.statut, "BROUILLON")
        self.assertEqual(self.article_etranger.stock_disponible, avant)
        self.assertTrue(LigneInventaire.objects.filter(pk=ligne.pk).exists())

    def test_mouvement_ne_peut_pas_associer_un_article_etranger(self):
        nombre_avant = MouvementStock.objects.count()
        stock_avant = self.article_etranger.stock_disponible

        reponse = self.client.post("/api/mouvements-stock/", {
            "article": self.article_etranger.pk,
            "type_mouvement": "ENTREE",
            "quantite": 8,
            "motif": "Tentative interentreprises",
        }, format="json")

        self.assertEqual(reponse.status_code, 404)
        self.assertEqual(MouvementStock.objects.count(), nombre_avant)
        self.assertEqual(self.article_etranger.stock_disponible, stock_avant)

    def test_ligne_d_inventaire_etrangere_est_inaccessible_et_non_modifiable(self):
        inventaire = Inventaire.objects.create(
            entreprise=self.entreprise_etrangere, nom="Inventaire hors périmètre"
        )
        ligne = LigneInventaire.objects.create(
            inventaire=inventaire, article=self.article_etranger, stock_theorique=2
        )

        reponse = self.client.patch(
            f"/api/lignes-inventaire/{ligne.pk}/",
            {"quantite_comptee": 9},
            format="json",
        )

        self.assertEqual(reponse.status_code, 404)
        ligne.refresh_from_db()
        self.assertIsNone(ligne.quantite_comptee)

    def test_ligne_locale_ne_peut_pas_etre_reliee_a_un_article_etranger(self):
        creation = self.client.post(
            "/api/inventaires/", {"nom": "Inventaire local"}, format="json"
        )
        ligne = LigneInventaire.objects.get(inventaire_id=creation.data["id"])

        reponse = self.client.patch(
            f"/api/lignes-inventaire/{ligne.pk}/",
            {"article": self.article_etranger.pk, "quantite_comptee": 3},
            format="json",
        )

        self.assertEqual(reponse.status_code, 400)
        ligne.refresh_from_db()
        self.assertEqual(ligne.article_id, self.article_local.pk)
        self.assertIsNone(ligne.quantite_comptee)

    def test_creation_inventaire_genere_des_lignes_du_tenant_actif_uniquement(self):
        reponse = self.client.post(
            "/api/inventaires/",
            {
                "nom": "Inventaire du tenant",
                "entreprise_id": self.entreprise_etrangere.pk,
            },
            format="json",
        )

        self.assertEqual(reponse.status_code, 201)
        inventaire = Inventaire.objects.get(pk=reponse.data["id"])
        self.assertEqual(inventaire.entreprise_id, self.entreprise.pk)
        articles_lignes = set(inventaire.lignes.values_list("article_id", flat=True))
        self.assertEqual(articles_lignes, {self.article_local.pk})

    def test_filtre_inventaire_invalide_est_refuse_proprement(self):
        reponse = self.client.get("/api/lignes-inventaire/?inventaire=pas-un-entier")
        self.assertEqual(reponse.status_code, 400)

    def test_inventaire_ne_peut_pas_etre_modifie_ou_supprime_par_identifiant(self):
        creation = self.client.post(
            "/api/inventaires/", {"nom": "Inventaire en lecture seule"}, format="json"
        )
        inventaire_id = creation.data["id"]

        modification = self.client.patch(
            f"/api/inventaires/{inventaire_id}/",
            {"nom": "Nom modifié"},
            format="json",
        )
        suppression = self.client.delete(f"/api/inventaires/{inventaire_id}/")

        self.assertIn(modification.status_code, (403, 405))
        self.assertIn(suppression.status_code, (403, 405))
        self.assertEqual(
            Inventaire.objects.get(pk=inventaire_id).nom,
            "Inventaire en lecture seule",
        )

    def test_ligne_incoherente_annule_toute_validation_sans_mouvement(self):
        second_article_local = Article.objects.create(
            entreprise=self.entreprise, nom="Second article local"
        )
        creation = self.client.post(
            "/api/inventaires/", {"nom": "Inventaire à contrôler"}, format="json"
        )
        self.assertEqual(creation.status_code, 201)
        inventaire = Inventaire.objects.get(pk=creation.data["id"])
        lignes = list(inventaire.lignes.order_by("id"))
        self.assertEqual(len(lignes), 2)
        for ligne in lignes:
            ligne.quantite_comptee = 4
            ligne.save(update_fields=["quantite_comptee"])

        # Simule une relation incohérente préexistante; l'API doit échouer avant toute écriture.
        ligne_incoherente = next(ligne for ligne in lignes if ligne.article_id == second_article_local.pk)
        ligne_incoherente.article = self.article_etranger
        ligne_incoherente.save(update_fields=["article"])
        mouvements_avant = MouvementStock.objects.count()
        stocks_avant = {
            self.article_local.pk: self.article_local.stock_disponible,
            self.article_etranger.pk: self.article_etranger.stock_disponible,
            second_article_local.pk: second_article_local.stock_disponible,
        }

        reponse = self.client.post(
            f"/api/inventaires/{inventaire.pk}/valider/", {}, format="json"
        )

        self.assertEqual(reponse.status_code, 400)
        inventaire.refresh_from_db()
        self.assertEqual(inventaire.statut, "BROUILLON")
        self.assertEqual(MouvementStock.objects.count(), mouvements_avant)
        for article in (self.article_local, self.article_etranger, second_article_local):
            article.refresh_from_db()
            self.assertEqual(article.stock_disponible, stocks_avant[article.pk])
