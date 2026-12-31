from decimal import Decimal

from utilisateurs.api_test_helpers import EntrepriseAPITestCase

from articles.models import Article
from clients.models import Client
from stocks.models import MouvementStock
from tresorerie.models import CompteTresorerie, MouvementTresorerie
from ventes.models import PaiementVente, Vente
from django.contrib.auth import get_user_model
from utilisateurs.models import AppartenanceEntreprise, Entreprise
from utilisateurs.permissions import CLE_SESSION_ENTREPRISE


class VenteApiTests(EntrepriseAPITestCase):
    def setUp(self):
        super().setUp()
        self.client_commercial = Client.objects.create(entreprise=self.entreprise, nom="Client test")
        self.article = Article.objects.create(entreprise=self.entreprise, nom="Cahier", prix_vente=2500)
        MouvementStock.objects.create(
            article=self.article, type_mouvement="ENTREE", quantite=10, motif="Réception"
        )
        CompteTresorerie.objects.create(
            entreprise=self.entreprise,
            nom="Caisse", type_compte="CAISSE", solde_initial=Decimal("100000")
        )

    def creer_vente(self, quantite=2, montant_paye="0", client=None):
        return self.client.post("/api/ventes/", {
            "client": client.pk if client else None,
            "montant_paye": montant_paye,
            "mode_paiement": "ESPECES",
            "lignes": [{"article": self.article.pk, "quantite": quantite}],
        }, format="json")

    def test_vente_payee_integralement_met_a_jour_stock_creance_et_tresorerie(self):
        reponse = self.creer_vente(quantite=2, montant_paye="5000", client=self.client_commercial)

        self.assertEqual(reponse.status_code, 201)
        vente = Vente.objects.get(pk=reponse.data["id"])
        self.article.refresh_from_db()
        # Le paiement initial doit alimenter le compte qui apparaît au résumé trésorerie.
        resume = self.client.get("/api/comptes-tresorerie/resume/").data

        self.assertEqual(vente.montant_total, Decimal("5000"))
        self.assertEqual(vente.reste_a_payer, Decimal("0"))
        self.assertEqual(vente.statut, "PAYEE")
        self.assertEqual(vente.cree_par_id, self.utilisateur_api.pk)
        self.assertEqual(self.article.stock_disponible, 8)
        self.assertEqual(vente.paiements.count(), 1)
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_vente__vente=vente).count(), 1)
        self.assertEqual(resume["solde_total"], Decimal("105000"))

    def test_vente_partiellement_payee_et_vente_a_credit_conservent_le_reste_du(self):
        partielle = self.creer_vente(quantite=2, montant_paye="1500", client=self.client_commercial)
        a_credit = self.creer_vente(quantite=1, client=self.client_commercial)

        self.assertEqual(partielle.status_code, 201)
        self.assertEqual(a_credit.status_code, 201)
        premiere = Vente.objects.get(pk=partielle.data["id"])
        seconde = Vente.objects.get(pk=a_credit.data["id"])
        self.article.refresh_from_db()

        self.assertEqual(premiere.reste_a_payer, Decimal("3500"))
        self.assertEqual(premiere.statut, "PARTIELLEMENT_PAYEE")
        self.assertEqual(seconde.reste_a_payer, Decimal("2500"))
        self.assertEqual(seconde.statut, "IMPAYEE")
        self.assertEqual(self.article.stock_disponible, 7)
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_vente__vente=premiere).count(), 1)
        self.assertFalse(MouvementTresorerie.objects.filter(paiement_vente__vente=seconde).exists())

    def test_paiement_superieur_au_reste_du_est_refuse_sans_ecriture(self):
        creation = self.creer_vente(quantite=2, montant_paye="1000")
        vente_id = creation.data["id"]

        reponse = self.client.post(f"/api/ventes/{vente_id}/paiement/", {
            "montant": "4500",
            "mode_paiement": "ESPECES",
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(PaiementVente.objects.filter(vente_id=vente_id).count(), 1)
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_vente__vente_id=vente_id).count(), 1)

    def test_vente_stock_insuffisant_et_reference_client_inexistante_sont_refuses(self):
        rupture = self.creer_vente(quantite=11)
        self.assertEqual(rupture.status_code, 400)
        self.assertEqual(Vente.objects.count(), 0)

        client_inexistant = self.client.post("/api/ventes/", {
            "client": 999999,
            "montant_paye": "0",
            "lignes": [{"article": self.article.pk, "quantite": 1}],
        }, format="json")
        self.assertEqual(client_inexistant.status_code, 400)
        self.assertEqual(Vente.objects.count(), 0)

    def test_quantite_invalide_et_montant_paye_negatif_sont_refuses(self):
        quantite_invalide = self.creer_vente(quantite=0)
        montant_negatif = self.creer_vente(quantite=1, montant_paye="-1")

        self.assertEqual(quantite_invalide.status_code, 400)
        self.assertEqual(montant_negatif.status_code, 400)
        self.assertEqual(Vente.objects.count(), 0)

    def test_facture_est_un_document_pdf(self):
        creation = self.creer_vente(quantite=1, montant_paye="0")
        self.assertEqual(creation.status_code, 201)

        reponse = self.client.get(f"/api/ventes/{creation.data['id']}/facture/")

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse["Content-Type"], "application/pdf")
        self.assertTrue(reponse.content.startswith(b"%PDF"))

    def test_api_ventes_expose_les_montants_reels_utilises_par_le_tableau_de_bord(self):
        creation = self.creer_vente(quantite=2, montant_paye="2500")
        self.assertEqual(creation.status_code, 201)

        reponse = self.client.get("/api/ventes/")
        ventes = reponse.data["results"] if isinstance(reponse.data, dict) else reponse.data
        vente = next(item for item in ventes if item["id"] == creation.data["id"])

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Decimal(vente["montant_total"]), Decimal("5000"))
        self.assertEqual(Decimal(vente["reste_a_payer"]), Decimal("2500"))

    def test_vente_refuse_un_client_et_un_article_de_tenants_differents(self):
        entreprise_article = Entreprise.objects.create(nom="Entreprise article")
        entreprise_client = Entreprise.objects.create(nom="Entreprise client")
        self.article.entreprise = entreprise_article
        self.article.save(update_fields=["entreprise"])
        client = Client.objects.create(nom="Client autre tenant", entreprise=entreprise_client)

        reponse = self.creer_vente(quantite=1, client=client)

        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(Vente.objects.count(), 0)

    def test_encaissement_refuse_un_compte_d_une_autre_entreprise(self):
        entreprise_compte = Entreprise.objects.create(nom="Entreprise caisse")
        compte = CompteTresorerie.objects.get(type_compte="CAISSE")
        compte.entreprise = entreprise_compte
        compte.save(update_fields=["entreprise"])
        creation = self.creer_vente(quantite=1, montant_paye="0")
        vente = Vente.objects.get(pk=creation.data["id"])

        reponse = self.client.post(f"/api/ventes/{vente.pk}/paiement/", {
            "montant": "1000",
            "mode_paiement": "ESPECES",
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        vente.refresh_from_db()
        self.assertEqual(vente.montant_paye, Decimal("0"))
        self.assertFalse(vente.paiements.exists())
        self.assertFalse(MouvementTresorerie.objects.filter(paiement_vente__vente=vente).exists())

    def test_champ_createur_envoye_par_client_est_refuse(self):
        autre_utilisateur = get_user_model().objects.create_user(
            username="createur-falsifie", password="Secret-vente-123!"
        )
        reponse = self.client.post("/api/ventes/", {
            "cree_par": autre_utilisateur.pk,
            "client": None,
            "montant_paye": "0",
            "lignes": [{"article": self.article.pk, "quantite": 1}],
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        self.assertFalse(Vente.objects.exists())

    def test_createur_est_immuable_apres_creation(self):
        creation = self.creer_vente(quantite=1)
        autre_utilisateur = get_user_model().objects.create_user(
            username="tentative-changement-createur", password="Secret-vente-123!"
        )

        reponse = self.client.patch(
            f"/api/ventes/{creation.data['id']}/",
            {"cree_par": autre_utilisateur.pk},
            format="json",
        )

        self.assertEqual(reponse.status_code, 400)
        vente = Vente.objects.get(pk=creation.data["id"])
        self.assertEqual(vente.cree_par_id, self.utilisateur_api.pk)

    def test_vendeur_ne_voit_que_ses_ventes_et_responsables_voient_le_tenant(self):
        vendeur_1 = get_user_model().objects.create_user(
            username="vendeur-vente-1", password="Secret-vente-123!"
        )
        vendeur_2 = get_user_model().objects.create_user(
            username="vendeur-vente-2", password="Secret-vente-123!"
        )
        gerant = get_user_model().objects.create_user(
            username="gerant-vente", password="Secret-vente-123!"
        )
        for utilisateur, role in (
            (vendeur_1, AppartenanceEntreprise.VENDEUR),
            (vendeur_2, AppartenanceEntreprise.VENDEUR),
            (gerant, AppartenanceEntreprise.GERANT),
        ):
            AppartenanceEntreprise.objects.create(
                utilisateur=utilisateur, entreprise=self.entreprise, role=role
            )
        vente_1 = Vente.objects.create(
            entreprise=self.entreprise, cree_par=vendeur_1
        )
        vente_2 = Vente.objects.create(
            entreprise=self.entreprise, cree_par=vendeur_2
        )

        def choisir_utilisateur(utilisateur):
            self.client.force_login(utilisateur)
            session = self.client.session
            session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
            session.save()

        choisir_utilisateur(vendeur_1)
        liste_vendeur = self.client.get("/api/ventes/")
        ids_vendeur = {vente["id"] for vente in liste_vendeur.data}
        self.assertIn(vente_1.pk, ids_vendeur)
        self.assertNotIn(vente_2.pk, ids_vendeur)
        self.assertEqual(
            self.client.get(f"/api/ventes/{vente_2.pk}/").status_code, 404
        )

        choisir_utilisateur(gerant)
        ids_gerant = {vente["id"] for vente in self.client.get("/api/ventes/").data}
        self.assertIn(vente_1.pk, ids_gerant)
        self.assertIn(vente_2.pk, ids_gerant)

        choisir_utilisateur(self.utilisateur_api)
        ids_admin = {vente["id"] for vente in self.client.get("/api/ventes/").data}
        self.assertIn(vente_1.pk, ids_admin)
        self.assertIn(vente_2.pk, ids_admin)

    def test_paiement_vente_etrangere_et_facture_etrangere_retournent_404(self):
        entreprise_etrangere = Entreprise.objects.create(nom="Entreprise hors vente")
        createur_etranger = get_user_model().objects.create_user(
            username="createur-etranger", password="Secret-vente-123!"
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=createur_etranger,
            entreprise=entreprise_etrangere,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )
        vente = Vente.objects.create(
            entreprise=entreprise_etrangere,
            cree_par=createur_etranger,
            montant_total=Decimal("1000"),
        )

        paiement = self.client.post(
            f"/api/ventes/{vente.pk}/paiement/",
            {"montant": "100", "mode_paiement": "ESPECES"},
            format="json",
        )
        facture = self.client.get(f"/api/ventes/{vente.pk}/facture/")

        self.assertEqual(paiement.status_code, 404)
        self.assertEqual(facture.status_code, 404)
        vente.refresh_from_db()
        self.assertEqual(vente.montant_paye, Decimal("0"))
        self.assertFalse(vente.paiements.exists())

    def test_vente_historique_sans_createur_est_preservee(self):
        # Simule une vente déjà en base avant la migration, sans inventer d'auteur.
        vente = Vente(
            entreprise=self.entreprise,
            numero="HIST-VENTE-0001",
            montant_total=Decimal("500"),
        )
        Vente.objects.bulk_create([vente])
        historique = Vente.objects.get(numero="HIST-VENTE-0001")
        historique.montant_total = Decimal("600")
        historique.save(update_fields=["montant_total"])

        historique.refresh_from_db()
        self.assertIsNone(historique.cree_par_id)
        self.assertEqual(historique.montant_total, Decimal("600"))
