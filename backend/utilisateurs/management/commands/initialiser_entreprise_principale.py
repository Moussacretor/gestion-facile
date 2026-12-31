from collections import defaultdict
from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import F

from achats.models import Achat, LigneAchat
from articles.models import Article
from clients.models import Client
from fournisseurs.models import Fournisseur
from stocks.models import Inventaire, LigneInventaire, MouvementStock
from tresorerie.models import CompteTresorerie, MouvementTresorerie
from utilisateurs.models import AppartenanceEntreprise, Entreprise
from ventes.models import LigneVente, Vente


NOM_ENTREPRISE = "Gestion Facile – Entreprise principale"
USERNAME_ADMIN = "admin"
USERNAME_SUPERADMIN = "moussapoudiougo"
MODELES_AVEC_ENTREPRISE = (
    Article,
    Client,
    Fournisseur,
    Vente,
    Achat,
    Inventaire,
    CompteTresorerie,
)


class Command(BaseCommand):
    help = "Prépare la première entreprise, son administrateur et, sur option, le rattachement historique."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Vérifie et affiche le plan sans écrire dans la base ni demander de mot de passe.",
        )
        parser.add_argument(
            "--rattacher-historique",
            action="store_true",
            help="Rattache dans la transaction les données métier encore sans entreprise.",
        )

    def handle(self, *args, **options):
        simulation = options["dry_run"]
        rattacher_historique = options["rattacher_historique"]
        superadmin = self._verifier_superadministrateur()
        etat = self._analyser_etat()
        comptes = self._verifier_relations(etat["entreprise"].pk if etat["entreprise"] else None)

        if simulation:
            self._afficher_plan(etat, comptes, rattacher_historique)
            return

        mot_de_passe = None
        if etat["utilisateur"] is None:
            mot_de_passe = self._demander_mot_de_passe()

        with transaction.atomic():
            # Le verrou du compte plateforme sérialise deux initialisations concurrentes.
            type(superadmin).objects.select_for_update().get(pk=superadmin.pk)
            etat = self._analyser_etat()
            comptes = self._verifier_relations(
                etat["entreprise"].pk if etat["entreprise"] else None
            )

            entreprise = etat["entreprise"]
            if entreprise is None:
                entreprise = Entreprise.objects.create(
                    nom=NOM_ENTREPRISE,
                    active=True,
                    devise="XOF",
                )
                self.stdout.write("Entreprise principale créée.")
            else:
                self.stdout.write("Entreprise principale déjà initialisée.")

            utilisateur = etat["utilisateur"]
            if utilisateur is None:
                # create_user applique le hacheur Django ; le secret n'est jamais affiché.
                utilisateur = get_user_model().objects.create_user(
                    username=USERNAME_ADMIN,
                    password=mot_de_passe,
                    is_active=True,
                    is_staff=False,
                    is_superuser=False,
                )
                self.stdout.write("Compte administrateur créé.")
            else:
                self.stdout.write("Compte admin existant vérifié, mot de passe inchangé.")

            AppartenanceEntreprise.objects.get_or_create(
                utilisateur=utilisateur,
                entreprise=entreprise,
                defaults={
                    "role": AppartenanceEntreprise.ADMINISTRATEUR,
                    "active": True,
                },
            )

            if rattacher_historique:
                rattaches = self._rattacher_donnees(entreprise)
                self.stdout.write(
                    "Données historiques rattachées : "
                    + ", ".join(f"{nom}={nombre}" for nom, nombre in rattaches.items())
                )
            else:
                self.stdout.write(
                    "Aucune donnée historique rattachée. "
                    "Relancer explicitement avec --rattacher-historique après validation."
                )

        self.stdout.write(self.style.SUCCESS("Initialisation terminée."))

    def _verifier_superadministrateur(self):
        utilisateur = get_user_model().objects.filter(
            username__iexact=USERNAME_SUPERADMIN
        ).first()
        if utilisateur is None or not utilisateur.is_active or not utilisateur.is_superuser:
            raise CommandError(
                f"Le superadministrateur actif '{USERNAME_SUPERADMIN}' est introuvable. "
                "Aucune opération n'a été effectuée."
            )
        return utilisateur

    def _analyser_etat(self):
        entreprises_cibles = list(Entreprise.objects.filter(nom=NOM_ENTREPRISE)[:2])
        toutes_entreprises = Entreprise.objects.count()
        utilisateurs_admin = list(
            get_user_model().objects.filter(username__iexact=USERNAME_ADMIN)[:2]
        )

        if len(entreprises_cibles) > 1:
            raise CommandError("Plusieurs entreprises portent déjà le nom cible ; intervention manuelle requise.")
        if len(utilisateurs_admin) > 1:
            raise CommandError("Plusieurs comptes correspondent à 'admin' ; intervention manuelle requise.")

        entreprise = entreprises_cibles[0] if entreprises_cibles else None
        utilisateur = utilisateurs_admin[0] if utilisateurs_admin else None

        if entreprise is None and toutes_entreprises:
            raise CommandError("Une autre entreprise existe déjà ; l'initialisation principale est ambiguë.")
        if utilisateur is not None and entreprise is None:
            raise CommandError("Le compte 'admin' existe sans entreprise cible ; aucune modification automatique n'est sûre.")

        if entreprise is None:
            if utilisateur is not None:
                raise CommandError("Le compte 'admin' existe déjà ; vérification manuelle requise.")
            return {"entreprise": None, "utilisateur": None}

        if not entreprise.active or entreprise.devise != "XOF":
            raise CommandError("L'entreprise cible existe avec un statut ou une devise inattendus.")
        if utilisateur is None:
            raise CommandError("L'entreprise cible existe sans son compte 'admin' ; état partiel ambigu.")
        if not utilisateur.is_active or utilisateur.is_staff or utilisateur.is_superuser:
            raise CommandError("Le compte 'admin' n'est pas un compte d'entreprise actif aux privilèges attendus.")

        appartenances = list(
            AppartenanceEntreprise.objects.filter(utilisateur=utilisateur)
        )
        if (
            len(appartenances) != 1
            or appartenances[0].entreprise_id != entreprise.pk
            or appartenances[0].role != AppartenanceEntreprise.ADMINISTRATEUR
            or not appartenances[0].active
        ):
            raise CommandError("Les appartenances du compte 'admin' sont ambiguës ou incorrectes.")

        return {"entreprise": entreprise, "utilisateur": utilisateur}

    def _verifier_relations(self, entreprise_id):
        """Contrôle tenants et relations avant toute création ou attribution historique."""
        for modele in MODELES_AVEC_ENTREPRISE:
            autres = modele.objects.filter(entreprise__isnull=False)
            if entreprise_id is None:
                if autres.exists():
                    raise CommandError(f"Des objets {modele._meta.label} sont déjà rattachés à une entreprise.")
            elif autres.exclude(entreprise_id=entreprise_id).exists():
                raise CommandError(f"Des objets {modele._meta.label} appartiennent à une autre entreprise.")

        incoherences = {
            "vente_client": Vente.objects.filter(
                entreprise__isnull=False,
                client__entreprise__isnull=False,
            ).exclude(entreprise_id=F("client__entreprise_id")).count(),
            "vente_article": LigneVente.objects.filter(
                vente__entreprise__isnull=False,
                article__entreprise__isnull=False,
            ).exclude(vente__entreprise_id=F("article__entreprise_id")).count(),
            "achat_fournisseur": Achat.objects.filter(
                entreprise__isnull=False,
                fournisseur__entreprise__isnull=False,
            ).exclude(entreprise_id=F("fournisseur__entreprise_id")).count(),
            "achat_article": LigneAchat.objects.filter(
                achat__entreprise__isnull=False,
                article__entreprise__isnull=False,
            ).exclude(achat__entreprise_id=F("article__entreprise_id")).count(),
            "inventaire_article": LigneInventaire.objects.filter(
                inventaire__entreprise__isnull=False,
                article__entreprise__isnull=False,
            ).exclude(inventaire__entreprise_id=F("article__entreprise_id")).count(),
            "paiement_vente_compte": MouvementTresorerie.objects.filter(
                paiement_vente__isnull=False,
                paiement_vente__vente__entreprise__isnull=False,
                compte__entreprise__isnull=False,
            ).exclude(paiement_vente__vente__entreprise_id=F("compte__entreprise_id")).count(),
            "paiement_achat_compte": MouvementTresorerie.objects.filter(
                paiement_achat__isnull=False,
                paiement_achat__achat__entreprise__isnull=False,
                compte__entreprise__isnull=False,
            ).exclude(paiement_achat__achat__entreprise_id=F("compte__entreprise_id")).count(),
        }
        problemes = {nom: nombre for nom, nombre in incoherences.items() if nombre}
        if problemes:
            raise CommandError(f"Relations interentreprises incohérentes : {problemes}")

        transferts = defaultdict(list)
        mouvements = MouvementTresorerie.objects.filter(
            origine="TRANSFERT", transfert_id__isnull=False
        ).values_list("transfert_id", "compte__entreprise_id")
        for transfert_id, tenant_id in mouvements:
            transferts[transfert_id].append(tenant_id)
        for transfert_id, tenants in transferts.items():
            tenants_assignes = {tenant for tenant in tenants if tenant is not None}
            if len(tenants) != 2 or len(tenants_assignes) > 1:
                raise CommandError(
                    f"Le transfert {transfert_id} est incomplet ou traverse plusieurs entreprises."
                )

        return {
            modele._meta.label: modele.objects.filter(entreprise__isnull=True).count()
            for modele in MODELES_AVEC_ENTREPRISE
        }

    @staticmethod
    def _demander_mot_de_passe():
        mot_de_passe = getpass("Mot de passe pour le compte admin : ")
        confirmation = getpass("Confirmer le mot de passe : ")
        if mot_de_passe != confirmation:
            raise CommandError("Les mots de passe ne correspondent pas.")
        if not mot_de_passe:
            raise CommandError("Le mot de passe ne peut pas être vide.")
        try:
            validate_password(mot_de_passe, user=get_user_model()(username=USERNAME_ADMIN))
        except DjangoValidationError as erreur:
            raise CommandError("Mot de passe refusé : " + "; ".join(erreur.messages)) from erreur
        return mot_de_passe

    def _rattacher_donnees(self, entreprise):
        """Rattache uniquement les modèles racine ; leurs lignes héritent du parent."""
        rattaches = {}
        for modele in MODELES_AVEC_ENTREPRISE:
            rattaches[modele._meta.label] = modele.objects.filter(
                entreprise__isnull=True
            ).update(entreprise=entreprise)
        return rattaches

    def _afficher_plan(self, etat, comptes, rattacher_historique):
        if etat["entreprise"] is None:
            self.stdout.write(f"À créer : entreprise '{NOM_ENTREPRISE}' active, devise XOF.")
            self.stdout.write(
                "À créer : compte admin actif, sans privilèges Django, puis appartenance ADMINISTRATEUR."
            )
            self.stdout.write("Le mot de passe sera demandé sans écho uniquement lors de l'exécution réelle.")
        else:
            self.stdout.write("Entreprise, compte admin et appartenance déjà cohérents : aucune création prévue.")

        self.stdout.write("Contrôle des relations métier : réussi.")
        if rattacher_historique:
            self.stdout.write("Simulation du rattachement historique :")
            for nom, nombre in comptes.items():
                self.stdout.write(f"  {nom} : {nombre} enregistrement(s) sans entreprise")
        else:
            self.stdout.write("Aucun rattachement historique demandé ; aucune donnée métier ne sera modifiée.")
        self.stdout.write(self.style.WARNING("Simulation terminée : aucune écriture effectuée."))
