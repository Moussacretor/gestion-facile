from decimal import Decimal

from django.contrib.auth import get_user_model

from utilisateurs.api_test_helpers import EntrepriseAPITestCase

from articles.models import Article
from achats.models import Achat, PaiementAchat
from fournisseurs.models import Fournisseur
from tresorerie.models import CompteTresorerie, MouvementTresorerie
from utilisateurs.models import AppartenanceEntreprise, Entreprise
from utilisateurs.permissions import CLE_SESSION_ENTREPRISE


class AchatApiTests(EntrepriseAPITestCase):
    def setUp(self):
        super().setUp()
        self.fournisseur = Fournisseur.objects.create(entreprise=self.entreprise, nom="Fournisseur test")
        self.article = Article.objects.create(entreprise=self.entreprise, nom="Huile", prix_vente=5000)
        CompteTresorerie.objects.create(
            entreprise=self.entreprise,
            nom="Caisse", type_compte="CAISSE", solde_initial=Decimal("100000")
        )

    def creer_achat(self, quantite=2, montant_paye="0", fournisseur=None):
        return self.client.post("/api/achats/", {
            "fournisseur": fournisseur.pk if fournisseur else self.fournisseur.pk,
            "montant_paye": montant_paye,
            "mode_paiement": "ESPECES",
            "lignes": [{
                "article": self.article.pk,
                "quantite": quantite,
                "prix_unitaire": "3000",
            }],
        }, format="json")

    def test_achat_integralement_regle_augmente_stock_et_diminue_tresorerie(self):
        reponse = self.creer_achat(quantite=2, montant_paye="6000")

        self.assertEqual(reponse.status_code, 201)
        achat = Achat.objects.get(pk=reponse.data["id"])
        # Une sortie d'achat doit être liée au paiement et au solde agrégé.
        resume = self.client.get("/api/comptes-tresorerie/resume/").data

        self.assertEqual(achat.montant_total, Decimal("6000"))
        self.assertEqual(achat.reste_a_payer, Decimal("0"))
        self.assertEqual(achat.statut, "PAYEE")
        self.assertEqual(self.article.stock_disponible, 2)
        self.assertEqual(achat.paiements.count(), 1)
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_achat__achat=achat).count(), 1)
        self.assertEqual(resume["solde_total"], Decimal("94000"))

    def test_paiement_partiel_et_complement_mettent_a_jour_la_dette(self):
        creation = self.creer_achat(quantite=2, montant_paye="2000")
        self.assertEqual(creation.status_code, 201)
        achat = Achat.objects.get(pk=creation.data["id"])

        paiement = self.client.post("/api/paiements-achats/", {
            "achat": achat.pk,
            "montant": "1000",
            "mode_paiement": "ESPECES",
            "observation": "Deuxième acompte",
        }, format="json")

        self.assertEqual(paiement.status_code, 201)
        achat.refresh_from_db()
        self.assertEqual(achat.montant_paye, Decimal("3000"))
        self.assertEqual(achat.reste_a_payer, Decimal("3000"))
        self.assertEqual(achat.statut, "PARTIELLEMENT_PAYEE")
        self.assertEqual(achat.paiements.count(), 2)
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_achat__achat=achat).count(), 2)
        self.assertEqual(self.article.stock_disponible, 2)

    def test_achat_sans_paiement_cree_dette_sans_sortie_financiere(self):
        reponse = self.creer_achat(quantite=3, montant_paye="0")

        self.assertEqual(reponse.status_code, 201)
        achat = Achat.objects.get(pk=reponse.data["id"])
        self.assertEqual(achat.reste_a_payer, Decimal("9000"))
        self.assertEqual(self.article.stock_disponible, 3)
        self.assertFalse(MouvementTresorerie.objects.filter(paiement_achat__achat=achat).exists())

    def test_paiement_superieur_au_reste_et_montant_negatif_sont_refuses(self):
        creation = self.creer_achat(quantite=2, montant_paye="1000")
        achat = Achat.objects.get(pk=creation.data["id"])

        trop_paye = self.client.post("/api/paiements-achats/", {
            "achat": achat.pk,
            "montant": "5001",
            "mode_paiement": "ESPECES",
        }, format="json")
        negatif = self.client.post("/api/paiements-achats/", {
            "achat": achat.pk,
            "montant": "-1",
            "mode_paiement": "ESPECES",
        }, format="json")

        self.assertEqual(trop_paye.status_code, 400)
        self.assertEqual(negatif.status_code, 400)
        achat.refresh_from_db()
        self.assertEqual(achat.montant_paye, Decimal("1000"))
        self.assertEqual(achat.paiements.count(), 1)
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_achat__achat=achat).count(), 1)

    def test_quantite_invalide_et_fournisseur_inexistant_sont_refuses(self):
        quantite_invalide = self.creer_achat(quantite=0)
        fournisseur_inexistant = self.creer_achat(fournisseur=Fournisseur(pk=999999))

        self.assertEqual(quantite_invalide.status_code, 400)
        self.assertEqual(fournisseur_inexistant.status_code, 400)
        self.assertEqual(Achat.objects.count(), 0)

    def test_suppression_achat_avec_paiement_est_refusee_et_preserve_historique(self):
        creation = self.creer_achat(quantite=1, montant_paye="1000")
        achat_id = creation.data["id"]

        suppression = self.client.delete(f"/api/achats/{achat_id}/")

        self.assertEqual(suppression.status_code, 400)
        self.assertTrue(Achat.objects.filter(pk=achat_id).exists())
        self.assertEqual(self.article.stock_disponible, 1)
        self.assertEqual(PaiementAchat.objects.filter(achat_id=achat_id).count(), 1)

    def test_api_achats_expose_les_restes_reels_utilises_par_le_tableau_de_bord(self):
        creation = self.creer_achat(quantite=2, montant_paye="1000")
        self.assertEqual(creation.status_code, 201)

        reponse = self.client.get("/api/achats/")
        achats = reponse.data["results"] if isinstance(reponse.data, dict) else reponse.data
        achat = next(item for item in achats if item["id"] == creation.data["id"])

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Decimal(achat["montant_total"]), Decimal("6000"))
        self.assertEqual(Decimal(achat["reste_a_payer"]), Decimal("5000"))

    def test_achat_refuse_un_fournisseur_et_un_article_de_tenants_differents(self):
        entreprise_article = Entreprise.objects.create(nom="Entreprise article achat")
        entreprise_fournisseur = Entreprise.objects.create(nom="Entreprise fournisseur")
        self.article.entreprise = entreprise_article
        self.article.save(update_fields=["entreprise"])
        fournisseur = Fournisseur.objects.create(
            nom="Fournisseur autre tenant", entreprise=entreprise_fournisseur
        )

        reponse = self.creer_achat(quantite=1, fournisseur=fournisseur)

        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(Achat.objects.count(), 0)

    def test_fournisseur_etranger_est_refuse_meme_si_l_article_est_local(self):
        entreprise_etrangere = Entreprise.objects.create(nom="Entreprise fournisseur étrangère")
        fournisseur = Fournisseur.objects.create(
            entreprise=entreprise_etrangere, nom="Fournisseur hors périmètre"
        )

        reponse = self.creer_achat(quantite=1, fournisseur=fournisseur)

        self.assertEqual(reponse.status_code, 400)
        self.assertFalse(Achat.objects.exists())
        self.assertEqual(self.article.stock_disponible, 0)

    def test_article_etranger_est_refuse_sans_creer_achat_ou_mouvement(self):
        entreprise_etrangere = Entreprise.objects.create(nom="Entreprise article étrangère")
        article = Article.objects.create(
            entreprise=entreprise_etrangere, nom="Article hors périmètre"
        )
        reponse = self.client.post("/api/achats/", {
            "fournisseur": self.fournisseur.pk,
            "montant_paye": "0",
            "lignes": [{
                "article": article.pk,
                "quantite": 1,
                "prix_unitaire": "3000",
            }],
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        self.assertFalse(Achat.objects.exists())
        self.assertEqual(article.stock_disponible, 0)

    def test_achat_etranger_est_inaccessible_par_liste_detail_et_paiement(self):
        entreprise_etrangere = Entreprise.objects.create(nom="Entreprise achat étrangère")
        fournisseur = Fournisseur.objects.create(
            entreprise=entreprise_etrangere, nom="Fournisseur étranger"
        )
        achat = Achat.objects.create(
            entreprise=entreprise_etrangere,
            fournisseur=fournisseur,
            montant_total=Decimal("5000"),
        )
        paiement_historique = PaiementAchat.objects.create(
            achat=achat, montant=Decimal("1000"), mode_paiement="ESPECES"
        )

        liste = self.client.get("/api/achats/")
        detail = self.client.get(f"/api/achats/{achat.pk}/")
        paiement_detail = self.client.get(
            f"/api/paiements-achats/{paiement_historique.pk}/"
        )
        tentative_paiement = self.client.post("/api/paiements-achats/", {
            "achat": achat.pk,
            "montant": "500",
            "mode_paiement": "ESPECES",
        }, format="json")

        self.assertEqual(liste.status_code, 200)
        self.assertNotIn(achat.pk, {item["id"] for item in liste.data})
        self.assertEqual(detail.status_code, 404)
        self.assertEqual(paiement_detail.status_code, 404)
        self.assertEqual(tentative_paiement.status_code, 400)
        achat.refresh_from_db()
        self.assertEqual(achat.montant_paye, Decimal("0"))
        self.assertEqual(achat.paiements.count(), 1)

    def test_compte_etranger_refuse_le_paiement_et_annule_toutes_les_ecritures(self):
        achat = Achat.objects.create(
            entreprise=self.entreprise,
            fournisseur=self.fournisseur,
            montant_total=Decimal("5000"),
        )
        compte = CompteTresorerie.objects.get(type_compte="CAISSE")
        entreprise_etrangere = Entreprise.objects.create(nom="Entreprise compte étrangère")
        compte.entreprise = entreprise_etrangere
        compte.save(update_fields=["entreprise"])

        reponse = self.client.post("/api/paiements-achats/", {
            "achat": achat.pk,
            "montant": "2000",
            "mode_paiement": "ESPECES",
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        achat.refresh_from_db()
        compte.refresh_from_db()
        self.assertEqual(achat.montant_paye, Decimal("0"))
        self.assertFalse(achat.paiements.exists())
        self.assertFalse(MouvementTresorerie.objects.filter(paiement_achat__achat=achat).exists())
        self.assertEqual(compte.solde_calcule, Decimal("100000"))

    def test_vendeur_ne_gagne_pas_acces_aux_achats_ni_aux_paiements(self):
        vendeur = get_user_model().objects.create_user(
            username="vendeur-sans-achats", password="Secret-achat-123!"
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

        self.assertEqual(self.client.get("/api/achats/").status_code, 403)
        self.assertEqual(self.client.get("/api/paiements-achats/").status_code, 403)
        self.assertEqual(self.client.post("/api/paiements-achats/", {}, format="json").status_code, 403)

    def test_gerant_conserve_le_droit_de_payer_un_achat_de_son_entreprise(self):
        gerant = get_user_model().objects.create_user(
            username="gerant-paiement-achat", password="Secret-achat-123!"
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=gerant,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.GERANT,
        )
        achat = Achat.objects.create(
            entreprise=self.entreprise,
            fournisseur=self.fournisseur,
            montant_total=Decimal("5000"),
        )
        self.client.force_login(gerant)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
        session.save()

        reponse = self.client.post("/api/paiements-achats/", {
            "achat": achat.pk,
            "montant": "1000",
            "mode_paiement": "ESPECES",
        }, format="json")

        self.assertEqual(reponse.status_code, 201)
        achat.refresh_from_db()
        self.assertEqual(achat.montant_paye, Decimal("1000"))

    def test_compte_inactif_refuse_le_paiement_sans_ecriture_partielle(self):
        achat = Achat.objects.create(
            entreprise=self.entreprise,
            fournisseur=self.fournisseur,
            montant_total=Decimal("5000"),
        )
        compte = CompteTresorerie.objects.get(type_compte="CAISSE")
        compte.actif = False
        compte.save(update_fields=["actif"])

        reponse = self.client.post("/api/paiements-achats/", {
            "achat": achat.pk,
            "montant": "1000",
            "mode_paiement": "ESPECES",
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        achat.refresh_from_db()
        self.assertEqual(achat.montant_paye, Decimal("0"))
        self.assertFalse(achat.paiements.exists())
        self.assertFalse(MouvementTresorerie.objects.filter(paiement_achat__achat=achat).exists())

    def test_identifiant_entreprise_envoye_par_client_est_ignore(self):
        entreprise_etrangere = Entreprise.objects.create(nom="Entreprise payload étrangère")
        reponse = self.client.post("/api/achats/", {
            "entreprise": entreprise_etrangere.pk,
            "fournisseur": self.fournisseur.pk,
            "montant_paye": "0",
            "lignes": [{
                "article": self.article.pk,
                "quantite": 1,
                "prix_unitaire": "3000",
            }],
        }, format="json")

        self.assertEqual(reponse.status_code, 201)
        achat = Achat.objects.get(pk=reponse.data["id"])
        self.assertEqual(achat.entreprise_id, self.entreprise.pk)

    def test_paiement_historique_reste_consultable_dans_son_entreprise(self):
        achat = Achat.objects.create(
            entreprise=self.entreprise,
            fournisseur=self.fournisseur,
            montant_total=Decimal("5000"),
            montant_paye=Decimal("1500"),
        )
        paiement = PaiementAchat.objects.create(
            achat=achat, montant=Decimal("1500"), mode_paiement="ESPECES"
        )

        reponse = self.client.get(f"/api/paiements-achats/{paiement.pk}/")

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.data["id"], paiement.pk)
        self.assertEqual(PaiementAchat.objects.filter(pk=paiement.pk).count(), 1)
