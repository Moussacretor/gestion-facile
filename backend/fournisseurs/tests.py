from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from achats.models import Achat
from articles.models import Article
from utilisateurs.api_test_helpers import EntrepriseAPITestCase
from utilisateurs.models import AppartenanceEntreprise, Entreprise
from utilisateurs.permissions import CLE_SESSION_ENTREPRISE

from .models import Fournisseur


class FournisseurApiIsolationTests(EntrepriseAPITestCase):
    """Vérifie l'isolation des fournisseurs et la conservation des achats liés."""

    def test_creation_utilise_le_tenant_actif_et_ignore_l_entreprise_envoyee(self):
        entreprise_etrangere = Entreprise.objects.create(nom="Autre entreprise fournisseurs")
        reponse_locale = self.client.post("/api/fournisseurs/", {
            "nom": "Fournisseur local",
            "entreprise_id": entreprise_etrangere.pk,
        }, format="json")

        utilisateur_etranger = get_user_model().objects.create_user(
            username="admin-fournisseur-etranger",
            password="Secret-fournisseur-test-123!",
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=utilisateur_etranger,
            entreprise=entreprise_etrangere,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )
        client_etranger = APIClient()
        client_etranger.force_login(utilisateur_etranger)
        session = client_etranger.session
        session[CLE_SESSION_ENTREPRISE] = entreprise_etrangere.pk
        session.save()
        reponse_etrangere = client_etranger.post("/api/fournisseurs/", {
            "nom": "Fournisseur autre entreprise",
        }, format="json")

        self.assertEqual(reponse_locale.status_code, 201)
        self.assertEqual(reponse_etrangere.status_code, 201)
        self.assertEqual(
            Fournisseur.objects.get(pk=reponse_locale.data["id"]).entreprise_id,
            self.entreprise.pk,
        )
        self.assertEqual(
            Fournisseur.objects.get(pk=reponse_etrangere.data["id"]).entreprise_id,
            entreprise_etrangere.pk,
        )

    def test_fournisseur_etranger_est_absent_des_listes_et_inaccessible_par_identifiant(self):
        fournisseur_etranger = Fournisseur.objects.create(
            entreprise=Entreprise.objects.create(nom="Tenant fournisseur privé"),
            nom="Fournisseur confidentiel",
            telephone="70000000",
        )
        detail = self.client.get(f"/api/fournisseurs/{fournisseur_etranger.pk}/")
        modification = self.client.patch(
            f"/api/fournisseurs/{fournisseur_etranger.pk}/",
            {"nom": "Nom modifié par un autre tenant"},
            format="json",
        )
        suppression = self.client.delete(
            f"/api/fournisseurs/{fournisseur_etranger.pk}/"
        )
        liste = self.client.get("/api/fournisseurs/")

        self.assertEqual(detail.status_code, 404)
        self.assertEqual(modification.status_code, 404)
        self.assertEqual(suppression.status_code, 404)
        self.assertEqual(liste.data, [])
        fournisseur_etranger.refresh_from_db()
        self.assertEqual(fournisseur_etranger.nom, "Fournisseur confidentiel")

    def test_recherche_retourne_uniquement_les_fournisseurs_du_tenant_actif(self):
        fournisseur_local = Fournisseur.objects.create(
            entreprise=self.entreprise,
            nom="Société Kanu Distribution",
            telephone="76000001",
        )
        Fournisseur.objects.create(
            entreprise=Entreprise.objects.create(nom="Tenant recherche fournisseur"),
            nom="Société Kanu Distribution",
            telephone="76000002",
        )

        reponse = self.client.get("/api/fournisseurs/?search=Kanu")

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual([item["id"] for item in reponse.data], [fournisseur_local.pk])

    def test_achat_refuse_un_fournisseur_etranger_et_un_article_local(self):
        fournisseur_etranger = Fournisseur.objects.create(
            entreprise=Entreprise.objects.create(nom="Tenant achat fournisseur"),
            nom="Fournisseur étranger achat",
        )
        article_local = Article.objects.create(
            entreprise=self.entreprise,
            nom="Article achat local",
            prix_vente=1000,
        )
        achats_avant = Achat.objects.count()

        reponse = self.client.post("/api/achats/", {
            "fournisseur": fournisseur_etranger.pk,
            "montant_paye": "0",
            "mode_paiement": "ESPECES",
            "lignes": [{
                "article": article_local.pk,
                "quantite": 1,
                "prix_unitaire": "500",
            }],
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(Achat.objects.count(), achats_avant)

    def test_suppression_d_un_fournisseur_avec_achats_preserve_l_historique(self):
        fournisseur = Fournisseur.objects.create(
            entreprise=self.entreprise,
            nom="Fournisseur historique",
        )
        achat = Achat.objects.create(
            entreprise=self.entreprise,
            fournisseur=fournisseur,
            montant_total=1200,
        )

        reponse = self.client.delete(f"/api/fournisseurs/{fournisseur.pk}/")

        self.assertEqual(reponse.status_code, 400)
        self.assertTrue(Fournisseur.objects.filter(pk=fournisseur.pk).exists())
        self.assertEqual(Achat.objects.get(pk=achat.pk).fournisseur_id, fournisseur.pk)

    def test_gerant_peut_gerer_les_fournisseurs_mais_vendeur_ne_le_peut_pas(self):
        gerant = get_user_model().objects.create_user(
            username="gerant-fournisseurs-test",
            password="Secret-fournisseur-test-123!",
        )
        vendeur = get_user_model().objects.create_user(
            username="vendeur-fournisseurs-test",
            password="Secret-fournisseur-test-123!",
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=gerant,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.GERANT,
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=vendeur,
            entreprise=self.entreprise,
            role=AppartenanceEntreprise.VENDEUR,
        )

        self.client.force_login(gerant)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
        session.save()
        creation_gerant = self.client.post(
            "/api/fournisseurs/", {"nom": "Fournisseur gérant"}, format="json"
        )
        self.assertEqual(creation_gerant.status_code, 201)

        self.client.force_login(vendeur)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
        session.save()
        self.assertEqual(self.client.get("/api/fournisseurs/").status_code, 403)
        creation_vendeur = self.client.post(
            "/api/fournisseurs/", {"nom": "Fournisseur vendeur"}, format="json"
        )
        self.assertEqual(creation_vendeur.status_code, 403)

    def test_acces_anonyme_refuse(self):
        client_anonyme = APIClient()
        self.assertEqual(client_anonyme.get("/api/fournisseurs/").status_code, 403)
