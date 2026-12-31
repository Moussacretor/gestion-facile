from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError

from utilisateurs.api_test_helpers import EntrepriseAPITestCase

from achats.models import Achat
from articles.models import Article
from fournisseurs.models import Fournisseur
from stocks.models import MouvementStock
from ventes.models import PaiementVente, Vente

from .models import CompteTresorerie, MouvementTresorerie
from .services import (
    effectuer_transfert,
    enregistrer_paiement_achat,
    enregistrer_paiement_vente,
)
from utilisateurs.models import AppartenanceEntreprise, Entreprise
from utilisateurs.permissions import CLE_SESSION_ENTREPRISE


class TresorerieApiTests(EntrepriseAPITestCase):
    def setUp(self):
        super().setUp()
        self.caisse = self.creer_compte("Caisse", "CAISSE", "100000")
        self.banque = self.creer_compte("Banque", "BANQUE", "50000")

    def creer_compte(self, nom, type_compte, solde):
        montant = Decimal(solde)
        return CompteTresorerie.objects.create(
            entreprise=self.entreprise,
            nom=nom,
            type_compte=type_compte,
            solde=montant,
            solde_initial=montant,
        )

    def test_entree_et_sortie_manuelles_ajustent_le_solde(self):
        """Les écritures manuelles modifient le solde calculé et son cache."""
        reponse_entree = self.client.post("/api/mouvements-tresorerie/", {
            "compte": self.caisse.pk,
            "type_mouvement": "ENTREE",
            "montant": "25000",
            "motif": "Apport en caisse",
        }, format="json")
        self.assertEqual(reponse_entree.status_code, 201)

        reponse_sortie = self.client.post("/api/mouvements-tresorerie/", {
            "compte": self.caisse.pk,
            "type_mouvement": "SORTIE",
            "montant": "10000",
            "motif": "Frais de livraison",
        }, format="json")
        self.assertEqual(reponse_sortie.status_code, 201)
        self.caisse.refresh_from_db()
        self.assertEqual(self.caisse.solde_calcule, Decimal("115000"))
        self.assertEqual(self.caisse.solde, Decimal("115000"))

    def test_sortie_superieure_au_solde_est_refusee(self):
        reponse = self.client.post("/api/mouvements-tresorerie/", {
            "compte": self.caisse.pk,
            "type_mouvement": "SORTIE",
            "montant": "100001",
            "motif": "Sortie impossible",
        }, format="json")
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(MouvementTresorerie.objects.count(), 0)

    def test_montant_nul_ou_negatif_est_refuse(self):
        for montant in ("0", "-1"):
            with self.subTest(montant=montant):
                reponse = self.client.post("/api/mouvements-tresorerie/", {
                    "compte": self.caisse.pk,
                    "type_mouvement": "ENTREE",
                    "montant": montant,
                    "motif": "Montant invalide",
                }, format="json")
                self.assertEqual(reponse.status_code, 400)
        self.assertEqual(MouvementTresorerie.objects.count(), 0)

    def test_transfert_invalide_ne_cree_aucune_jambe(self):
        reponses = [
            self.client.post("/api/transferts-tresorerie/", {
                "compte_source": self.caisse.pk,
                "compte_destination": self.caisse.pk,
                "montant": "1000",
                "motif": "Même compte",
            }, format="json"),
            self.client.post("/api/transferts-tresorerie/", {
                "compte_source": self.caisse.pk,
                "compte_destination": self.banque.pk,
                "montant": "100001",
                "motif": "Solde dépassé",
            }, format="json"),
            self.client.post("/api/transferts-tresorerie/", {
                "compte_source": 999999,
                "compte_destination": self.banque.pk,
                "montant": "1000",
                "motif": "Compte absent",
            }, format="json"),
        ]

        self.assertTrue(all(reponse.status_code == 400 for reponse in reponses))
        self.assertEqual(MouvementTresorerie.objects.count(), 0)

    def test_transfert_entre_entreprises_est_refuse(self):
        entreprise_source = Entreprise.objects.create(nom="Entreprise source")
        entreprise_destination = Entreprise.objects.create(nom="Entreprise destination")
        self.caisse.entreprise = entreprise_source
        self.caisse.save(update_fields=["entreprise"])
        self.banque.entreprise = entreprise_destination
        self.banque.save(update_fields=["entreprise"])

        reponse = self.client.post("/api/transferts-tresorerie/", {
            "compte_source": self.caisse.pk,
            "compte_destination": self.banque.pk,
            "montant": "1000",
            "motif": "Transfert inter-entreprises interdit",
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        self.assertFalse(MouvementTresorerie.objects.filter(origine="TRANSFERT").exists())

    def test_journal_filtre_par_compte_et_type(self):
        MouvementTresorerie.objects.create(
            compte=self.caisse,
            type_mouvement="ENTREE",
            montant=Decimal("5000"),
            libelle="Encaissement filtrable",
        )
        MouvementTresorerie.objects.create(
            compte=self.banque,
            type_mouvement="SORTIE",
            montant=Decimal("3000"),
            libelle="Dépense bancaire",
        )
        reponse = self.client.get(
            f"/api/mouvements-tresorerie/?compte={self.caisse.pk}&type=ENTREE"
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(len(reponse.data["results"]), 1)
        self.assertEqual(reponse.data["results"][0]["compte"], self.caisse.pk)
        self.assertEqual(reponse.data["results"][0]["type_mouvement"], "ENTREE")

    def test_journal_refuse_une_date_invalide_sans_erreur_serveur(self):
        """Les dates impossibles sont des erreurs de saisie, pas des erreurs 500."""
        for valeur in ("invalide", "2026-02-30"):
            with self.subTest(date=valeur):
                reponse = self.client.get(
                    "/api/mouvements-tresorerie/", {"date_debut": valeur}
                )
                self.assertEqual(reponse.status_code, 400)

    def test_annulation_d_un_mouvement_inexistant_retourne_404(self):
        reponse = self.client.post(
            "/api/mouvements-tresorerie/999999/annuler/", {}, format="json"
        )
        self.assertEqual(reponse.status_code, 404)

    def test_compte_peut_etre_cree_renomme_et_desactive(self):
        creation = self.client.post("/api/comptes-tresorerie/", {
            "nom": "Portefeuille marchand",
            "type_compte": "MOBILE_MONEY",
        }, format="json")
        self.assertEqual(creation.status_code, 201)
        self.assertEqual(creation.data["solde"], "0")
        self.assertIn("date_creation", creation.data)

        modification = self.client.patch(
            f"/api/comptes-tresorerie/{creation.data['id']}/",
            {"nom": "Orange Money", "actif": False},
            format="json",
        )
        self.assertEqual(modification.status_code, 200)
        self.assertEqual(modification.data["nom"], "Orange Money")
        self.assertFalse(modification.data["actif"])

    def test_transfert_cree_deux_ecritures_de_meme_montant(self):
        reponse = self.client.post("/api/transferts-tresorerie/", {
            "compte_source": self.caisse.pk,
            "compte_destination": self.banque.pk,
            "montant": "30000",
            "motif": "Dépôt en banque",
        }, format="json")
        self.assertEqual(reponse.status_code, 201)
        mouvements = MouvementTresorerie.objects.filter(origine="TRANSFERT")
        self.assertEqual(mouvements.count(), 2)
        self.assertEqual(mouvements.values_list("montant", flat=True).distinct().count(), 1)
        self.caisse.refresh_from_db()
        self.banque.refresh_from_db()
        self.assertEqual(self.caisse.solde_calcule, Decimal("70000"))
        self.assertEqual(self.banque.solde_calcule, Decimal("80000"))
        self.assertEqual(self.caisse.solde_calcule + self.banque.solde_calcule, Decimal("150000"))

        annulation = self.client.post(
            f"/api/mouvements-tresorerie/{reponse.data['id']}/annuler/", {}, format="json"
        )
        self.assertEqual(annulation.status_code, 201)
        self.caisse.refresh_from_db()
        self.banque.refresh_from_db()
        self.assertEqual(self.caisse.solde_calcule, Decimal("100000"))
        self.assertEqual(self.banque.solde_calcule, Decimal("50000"))

    def test_paiement_partiel_achat_debite_le_compte_une_fois(self):
        fournisseur = Fournisseur.objects.create(entreprise=self.entreprise, nom="Fournisseur de test")
        achat = Achat.objects.create(
            entreprise=self.entreprise,
            fournisseur=fournisseur,
            montant_total=Decimal("80000"),
            mode_paiement="ESPECES",
        )
        reponse = self.client.post("/api/paiements-achats/", {
            "achat": achat.pk,
            "montant": "25000",
            "mode_paiement": "ESPECES",
            "observation": "Acompte",
        }, format="json")
        self.assertEqual(reponse.status_code, 201)
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_achat_id=reponse.data["id"]).count(), 1)
        achat.refresh_from_db()
        self.caisse.refresh_from_db()
        self.assertEqual(achat.montant_paye, Decimal("25000"))
        self.assertEqual(self.caisse.solde_calcule, Decimal("75000"))

    def test_paiement_achat_sans_solde_est_atomiquement_refuse(self):
        fournisseur = Fournisseur.objects.create(entreprise=self.entreprise, nom="Fournisseur sans provision")
        achat = Achat.objects.create(
            entreprise=self.entreprise,
            fournisseur=fournisseur,
            montant_total=Decimal("120000"),
            mode_paiement="ESPECES",
        )

        reponse = self.client.post("/api/paiements-achats/", {
            "achat": achat.pk,
            "montant": "120000",
            "mode_paiement": "ESPECES",
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        # Le rollback doit préserver ensemble le paiement, la dette et le journal financier.
        achat.refresh_from_db()
        self.assertEqual(achat.montant_paye, Decimal("0"))
        self.assertFalse(achat.paiements.exists())
        self.assertEqual(MouvementTresorerie.objects.count(), 0)
        self.assertEqual(self.caisse.solde_calcule, Decimal("100000"))

    def test_paiement_initial_achat_debite_le_compte_une_seule_fois(self):
        fournisseur = Fournisseur.objects.create(entreprise=self.entreprise, nom="Fournisseur initial")
        article = Article.objects.create(entreprise=self.entreprise, nom="Produit acheté", prix_vente=10000)
        reponse = self.client.post("/api/achats/", {
            "fournisseur": fournisseur.pk,
            "montant_paye": "20000",
            "mode_paiement": "ESPECES",
            "lignes": [{"article": article.pk, "quantite": 3, "prix_unitaire": "10000"}],
        }, format="json")
        self.assertEqual(reponse.status_code, 201)
        paiement = Achat.objects.get(pk=reponse.data["id"]).paiements.get()
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_achat=paiement).count(), 1)
        self.caisse.refresh_from_db()
        self.assertEqual(self.caisse.solde_calcule, Decimal("80000"))

    def test_encaissement_vente_alimente_le_compte_une_fois(self):
        vente = Vente.objects.create(
            entreprise=self.entreprise,
            cree_par=self.utilisateur_api,
            montant_total=Decimal("60000"),
        )
        reponse = self.client.post(f"/api/ventes/{vente.pk}/paiement/", {
            "montant": "20000",
            "mode_paiement": "ESPECES",
            "observation": "Acompte client",
        }, format="json")
        self.assertEqual(reponse.status_code, 200)
        paiement = PaiementVente.objects.get(vente=vente)
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_vente=paiement).count(), 1)
        self.caisse.refresh_from_db()
        self.assertEqual(self.caisse.solde_calcule, Decimal("120000"))
        self.assertEqual(reponse.data["montant_paye"], "20000")

    def test_paiement_initial_vente_est_comptabilise_une_seule_fois(self):
        article = Article.objects.create(entreprise=self.entreprise, nom="Article de test", prix_vente=Decimal("10000"))
        MouvementStock.objects.create(
            article=article, type_mouvement="ENTREE", quantite=5, motif="Stock initial"
        )
        reponse = self.client.post("/api/ventes/", {
            "client": None,
            "montant_paye": "15000",
            "mode_paiement": "ESPECES",
            "lignes": [{"article": article.pk, "quantite": 2}],
        }, format="json")
        self.assertEqual(reponse.status_code, 201)
        paiement = PaiementVente.objects.get(vente_id=reponse.data["id"])
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_vente=paiement).count(), 1)
        self.caisse.refresh_from_db()
        self.assertEqual(self.caisse.solde_calcule, Decimal("115000"))

    def test_service_de_vente_est_idempotent_pour_un_paiement(self):
        vente = Vente.objects.create(
            entreprise=self.entreprise,
            cree_par=self.utilisateur_api,
            montant_total=Decimal("10000"),
        )
        paiement = PaiementVente.objects.create(vente=vente, montant=Decimal("5000"))
        premier = enregistrer_paiement_vente(paiement)
        second = enregistrer_paiement_vente(paiement)
        self.assertEqual(premier.pk, second.pk)
        self.assertEqual(MouvementTresorerie.objects.filter(paiement_vente=paiement).count(), 1)

    def test_annulation_manuelle_est_auditee_et_non_rejouable(self):
        entree = self.client.post("/api/mouvements-tresorerie/", {
            "compte": self.caisse.pk,
            "type_mouvement": "ENTREE",
            "montant": "12000",
            "motif": "Correction à annuler",
        }, format="json")
        self.assertEqual(entree.status_code, 201)

        annulation = self.client.post(
            f"/api/mouvements-tresorerie/{entree.data['id']}/annuler/",
            {},
            format="json",
        )
        self.assertEqual(annulation.status_code, 201)
        self.assertEqual(annulation.data["origine"], "ANNULATION")
        self.caisse.refresh_from_db()
        self.assertEqual(self.caisse.solde_calcule, Decimal("100000"))

        seconde_annulation = self.client.post(
            f"/api/mouvements-tresorerie/{entree.data['id']}/annuler/",
            {},
            format="json",
        )
        self.assertEqual(seconde_annulation.status_code, 400)

    def test_annulation_entree_est_refusee_si_les_fonds_ont_ete_depenses(self):
        entree = self.client.post("/api/mouvements-tresorerie/", {
            "compte": self.caisse.pk,
            "type_mouvement": "ENTREE",
            "montant": "20000",
            "motif": "Apport temporaire",
        }, format="json")
        self.assertEqual(entree.status_code, 201)
        self.client.post("/api/mouvements-tresorerie/", {
            "compte": self.caisse.pk,
            "type_mouvement": "SORTIE",
            "montant": "115000",
            "motif": "Dépense ultérieure",
        }, format="json")

        annulation = self.client.post(
            f"/api/mouvements-tresorerie/{entree.data['id']}/annuler/", {}, format="json"
        )

        self.assertEqual(annulation.status_code, 400)
        self.assertEqual(
            MouvementTresorerie.objects.filter(origine="ANNULATION").count(), 0
        )


class TresorerieModeleTests(EntrepriseAPITestCase):
    def test_resume_agrege_les_operations_reelles(self):
        compte = CompteTresorerie.objects.create(
            entreprise=self.entreprise,
            nom="Mobile Money", type_compte="MOBILE_MONEY", solde_initial=Decimal("1000")
        )
        MouvementTresorerie.objects.create(
            compte=compte, type_mouvement="ENTREE", montant=Decimal("700"), libelle="Encaissement"
        )
        MouvementTresorerie.objects.create(
            compte=compte, type_mouvement="SORTIE", montant=Decimal("200"), libelle="Frais"
        )
        reponse = self.client.get("/api/comptes-tresorerie/resume/")
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.data["solde_total"], Decimal("1500"))
        self.assertEqual(reponse.data["total_entrees"], Decimal("700"))
        self.assertEqual(reponse.data["total_sorties"], Decimal("200"))


class TresorerieIsolationTests(EntrepriseAPITestCase):
    """Vérifie qu'aucun compte ou mouvement ne traverse la frontière tenant."""

    def setUp(self):
        super().setUp()
        self.entreprise_etrangere = Entreprise.objects.create(
            nom="Entreprise financière étrangère"
        )
        self.compte_local = CompteTresorerie.objects.create(
            entreprise=self.entreprise,
            nom="Caisse locale",
            type_compte="CAISSE",
            solde_initial=Decimal("10000"),
            solde=Decimal("10000"),
        )
        self.compte_local_destination = CompteTresorerie.objects.create(
            entreprise=self.entreprise,
            nom="Banque locale",
            type_compte="BANQUE",
            solde_initial=Decimal("5000"),
            solde=Decimal("5000"),
        )
        self.compte_etranger = CompteTresorerie.objects.create(
            entreprise=self.entreprise_etrangere,
            nom="Mobile Money étranger",
            type_compte="MOBILE_MONEY",
            solde_initial=Decimal("7000"),
            solde=Decimal("7000"),
        )

    def test_compte_etranger_est_absent_des_listes_et_inaccessible_par_identifiant(self):
        liste = self.client.get("/api/comptes-tresorerie/")
        detail = self.client.get(
            f"/api/comptes-tresorerie/{self.compte_etranger.pk}/"
        )
        modification = self.client.patch(
            f"/api/comptes-tresorerie/{self.compte_etranger.pk}/",
            {"nom": "Tentative de modification"},
            format="json",
        )

        self.assertEqual(liste.status_code, 200)
        self.assertNotIn(self.compte_etranger.pk, {item["id"] for item in liste.data})
        self.assertEqual(detail.status_code, 404)
        self.assertEqual(modification.status_code, 404)
        self.compte_etranger.refresh_from_db()
        self.assertEqual(self.compte_etranger.nom, "Mobile Money étranger")

    def test_chaque_entreprise_peut_creer_ses_comptes_caisse_et_banque(self):
        utilisateur_etranger = get_user_model().objects.create_user(
            username="admin-autre-tresorerie",
            password="Secret-tresorerie-123!",
        )
        AppartenanceEntreprise.objects.create(
            utilisateur=utilisateur_etranger,
            entreprise=self.entreprise_etrangere,
            role=AppartenanceEntreprise.ADMINISTRATEUR,
        )

        # La session et l'appartenance choisissent le tenant ; le client ne fournit
        # jamais d'identifiant d'entreprise dans le corps de la requête.
        self.client.force_login(utilisateur_etranger)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise_etrangere.pk
        session.save()
        caisse = self.client.post("/api/comptes-tresorerie/", {
            "nom": "Caisse deuxième entreprise",
            "type_compte": "CAISSE",
        }, format="json")
        banque = self.client.post("/api/comptes-tresorerie/", {
            "nom": "Banque deuxième entreprise",
            "type_compte": "BANQUE",
        }, format="json")

        self.assertEqual(caisse.status_code, 201)
        self.assertEqual(banque.status_code, 201)
        self.assertEqual(
            CompteTresorerie.objects.get(pk=caisse.data["id"]).entreprise_id,
            self.entreprise_etrangere.pk,
        )
        self.assertEqual(
            CompteTresorerie.objects.get(pk=banque.data["id"]).entreprise_id,
            self.entreprise_etrangere.pk,
        )

    def test_une_entreprise_ne_peut_pas_creer_deux_comptes_du_meme_type(self):
        reponse = self.client.post("/api/comptes-tresorerie/", {
            "nom": "Deuxième caisse locale",
            "type_compte": "CAISSE",
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(
            CompteTresorerie.objects.filter(
                entreprise=self.entreprise,
                type_compte="CAISSE",
            ).count(),
            1,
        )

    def test_une_entreprise_ne_peut_pas_modifier_un_compte_vers_un_type_deja_utilise(self):
        reponse = self.client.patch(
            f"/api/comptes-tresorerie/{self.compte_local_destination.pk}/",
            {"type_compte": "CAISSE"},
            format="json",
        )

        self.assertEqual(reponse.status_code, 400)
        self.compte_local_destination.refresh_from_db()
        self.assertEqual(self.compte_local_destination.type_compte, "BANQUE")

    def test_mouvement_manuel_ne_peut_pas_utiliser_un_compte_etranger(self):
        avant = MouvementTresorerie.objects.count()
        reponse = self.client.post("/api/mouvements-tresorerie/", {
            "compte": self.compte_etranger.pk,
            "type_mouvement": "ENTREE",
            "montant": "1000",
            "motif": "Entrée interentreprises interdite",
        }, format="json")

        self.assertEqual(reponse.status_code, 404)
        self.assertEqual(MouvementTresorerie.objects.count(), avant)
        self.compte_etranger.refresh_from_db()
        self.assertEqual(self.compte_etranger.solde_calcule, Decimal("7000"))

    def test_transfert_interentreprises_refuse_les_identifiants_etrangers(self):
        reponse = self.client.post("/api/transferts-tresorerie/", {
            "compte_source": self.compte_local.pk,
            "compte_destination": self.compte_etranger.pk,
            "montant": "1000",
            "motif": "Transfert entre deux entreprises",
        }, format="json")

        self.assertEqual(reponse.status_code, 400)
        self.assertFalse(MouvementTresorerie.objects.filter(origine="TRANSFERT").exists())
        self.compte_local.refresh_from_db()
        self.compte_etranger.refresh_from_db()
        self.assertEqual(self.compte_local.solde_calcule, Decimal("10000"))
        self.assertEqual(self.compte_etranger.solde_calcule, Decimal("7000"))

    def test_service_transfert_verrouille_le_tenant_et_ne_cree_aucune_jambe(self):
        with self.assertRaises(ValidationError):
            effectuer_transfert(
                compte_source_id=self.compte_local.pk,
                compte_destination_id=self.compte_etranger.pk,
                montant=Decimal("1000"),
                libelle="Transfert de test interentreprises",
                entreprise_id=self.entreprise.pk,
            )

        self.assertFalse(MouvementTresorerie.objects.filter(origine="TRANSFERT").exists())
        self.compte_local.refresh_from_db()
        self.assertEqual(self.compte_local.solde_calcule, Decimal("10000"))

    def test_lecture_et_annulation_d_un_mouvement_etranger_retournent_404(self):
        mouvement = MouvementTresorerie.objects.create(
            compte=self.compte_etranger,
            type_mouvement="ENTREE",
            montant=Decimal("1000"),
            libelle="Mouvement étranger historique",
        )

        detail = self.client.get(f"/api/mouvements-tresorerie/{mouvement.pk}/")
        annulation = self.client.post(
            f"/api/mouvements-tresorerie/{mouvement.pk}/annuler/",
            {},
            format="json",
        )

        self.assertEqual(detail.status_code, 404)
        self.assertEqual(annulation.status_code, 404)
        self.assertFalse(MouvementTresorerie.objects.filter(origine="ANNULATION").exists())
        self.compte_etranger.refresh_from_db()
        self.assertEqual(self.compte_etranger.solde_calcule, Decimal("8000"))

    def test_mouvements_ne_peuvent_etre_modifies_ou_supprimes_par_l_api(self):
        mouvement = MouvementTresorerie.objects.create(
            compte=self.compte_local,
            type_mouvement="ENTREE",
            montant=Decimal("500"),
            libelle="Mouvement non modifiable",
        )
        url = f"/api/mouvements-tresorerie/{mouvement.pk}/"

        modification = self.client.patch(
            url, {"montant": "900"}, format="json"
        )
        suppression = self.client.delete(url)

        # La permission du rôle refuse la modification avant la méthode HTTP.
        self.assertEqual(modification.status_code, 403)
        self.assertEqual(suppression.status_code, 403)
        mouvement.refresh_from_db()
        self.assertEqual(mouvement.montant, Decimal("500"))

    def test_resume_ne_totalise_que_les_comptes_de_l_entreprise_active(self):
        MouvementTresorerie.objects.create(
            compte=self.compte_etranger,
            type_mouvement="ENTREE",
            montant=Decimal("9000"),
            libelle="Entrée étrangère",
        )

        reponse = self.client.get("/api/comptes-tresorerie/resume/")

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.data["solde_total"], Decimal("15000"))
        self.assertEqual(reponse.data["total_entrees"], Decimal("0"))
        self.assertNotIn(
            self.compte_etranger.pk,
            {compte["id"] for compte in reponse.data["comptes"]},
        )

    def test_role_gerant_peut_transferer_mais_vendeur_ne_peut_pas_acceder_aux_finances(self):
        gerant = get_user_model().objects.create_user(
            username="gerant-tresorerie-test", password="Secret-tresorerie-123!"
        )
        vendeur = get_user_model().objects.create_user(
            username="vendeur-tresorerie-test", password="Secret-tresorerie-123!"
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
        transfert = self.client.post("/api/transferts-tresorerie/", {
            "compte_source": self.compte_local.pk,
            "compte_destination": self.compte_local_destination.pk,
            "montant": "1000",
            "motif": "Transfert gérant autorisé",
        }, format="json")
        self.assertEqual(transfert.status_code, 201)

        self.client.force_login(vendeur)
        session = self.client.session
        session[CLE_SESSION_ENTREPRISE] = self.entreprise.pk
        session.save()
        self.assertEqual(self.client.get("/api/comptes-tresorerie/").status_code, 403)
        self.assertEqual(self.client.get("/api/mouvements-tresorerie/").status_code, 403)
        self.assertEqual(
            self.client.post("/api/transferts-tresorerie/", {
                "compte_source": self.compte_local.pk,
                "compte_destination": self.compte_local_destination.pk,
                "montant": "1000",
                "motif": "Transfert vendeur interdit",
            }, format="json").status_code,
            403,
        )

    def test_service_paiement_vente_refuse_un_tenant_different_et_ne_cree_pas_de_mouvement(self):
        from ventes.models import PaiementVente, Vente

        vente = Vente.objects.create(
            entreprise=self.entreprise_etrangere,
            cree_par=self.utilisateur_api,
            montant_total=Decimal("3000"),
        )
        paiement = PaiementVente.objects.create(
            vente=vente,
            montant=Decimal("1000"),
            mode_paiement="ESPECES",
        )

        with self.assertRaises(ValidationError):
            enregistrer_paiement_vente(
                paiement,
                entreprise_id=self.entreprise.pk,
            )

        self.assertFalse(MouvementTresorerie.objects.filter(paiement_vente=paiement).exists())

    def test_paiement_achat_etranger_ne_peut_pas_debiter_un_compte_local(self):
        from achats.models import Achat, PaiementAchat
        from fournisseurs.models import Fournisseur

        fournisseur = Fournisseur.objects.create(
            entreprise=self.entreprise_etrangere,
            nom="Fournisseur étranger trésorerie",
        )
        achat = Achat.objects.create(
            entreprise=self.entreprise_etrangere,
            fournisseur=fournisseur,
            montant_total=Decimal("2000"),
        )
        paiement = PaiementAchat.objects.create(
            achat=achat,
            montant=Decimal("1000"),
            mode_paiement="ESPECES",
        )

        # L'absence de compte caisse dans l'entreprise étrangère empêche le service
        # de réutiliser le compte local, même si le paiement est valide en soi.
        with self.assertRaises(ValidationError):
            enregistrer_paiement_achat(paiement)

        self.assertFalse(MouvementTresorerie.objects.filter(paiement_achat=paiement).exists())
        self.compte_local.refresh_from_db()
        self.assertEqual(self.compte_local.solde_calcule, Decimal("10000"))

    def test_transfert_atomique_rollback_si_la_deuxieme_jambe_echoue(self):
        creation_reelle = MouvementTresorerie.objects.create
        appels = {"nombre": 0}

        def creer_avec_echec(**kwargs):
            appels["nombre"] += 1
            if appels["nombre"] == 2:
                raise RuntimeError("Échec simulé à la deuxième jambe.")
            return creation_reelle(**kwargs)

        with patch.object(
            MouvementTresorerie.objects,
            "create",
            side_effect=creer_avec_echec,
        ):
            with self.assertRaises(RuntimeError):
                effectuer_transfert(
                    compte_source_id=self.compte_local.pk,
                    compte_destination_id=self.compte_local_destination.pk,
                    montant=Decimal("1000"),
                    libelle="Transfert atomique",
                    entreprise_id=self.entreprise.pk,
                )

        self.assertEqual(appels["nombre"], 2)
        self.assertFalse(MouvementTresorerie.objects.filter(origine="TRANSFERT").exists())
        self.compte_local.refresh_from_db()
        self.compte_local_destination.refresh_from_db()
        self.assertEqual(self.compte_local.solde_calcule, Decimal("10000"))
        self.assertEqual(self.compte_local_destination.solde_calcule, Decimal("5000"))
