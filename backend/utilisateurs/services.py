from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from .models import AppartenanceEntreprise, Entreprise
from .permissions import ROLE_ADMINISTRATEUR, ROLE_GERANT, ROLE_VENDEUR


ROLES_GERABLES_PAR_TENANT = {ROLE_GERANT, ROLE_VENDEUR}


def _admins_actifs(entreprise, exclure=None):
    membres = AppartenanceEntreprise.objects.filter(
        entreprise=entreprise,
        role=ROLE_ADMINISTRATEUR,
        active=True,
        utilisateur__is_active=True,
    )
    if exclure is not None:
        membres = membres.exclude(pk=exclure.pk)
    return membres.count()


@transaction.atomic
def modifier_appartenance(*, appartenance_id, entreprise_id, role=None, active=None):
    """Modifie un membre sous verrou et préserve le dernier administrateur actif."""
    # Toutes les modifications d'un tenant se sérialisent sur sa ligne entreprise.
    entreprise = Entreprise.objects.select_for_update().filter(pk=entreprise_id).first()
    if entreprise is None:
        raise NotFound("Entreprise introuvable.")
    appartenance = (
        AppartenanceEntreprise.objects.select_for_update()
        .select_related("utilisateur")
        .filter(pk=appartenance_id, entreprise=entreprise)
        .first()
    )
    if appartenance is None:
        raise NotFound("Appartenance introuvable.")

    nouveau_role = role if role is not None else appartenance.role
    nouvelle_activite = active if active is not None else appartenance.active
    valider_role(nouveau_role)
    retire_admin_actif = (
        appartenance.role == ROLE_ADMINISTRATEUR
        and appartenance.active
        and appartenance.utilisateur.is_active
        and (nouveau_role != ROLE_ADMINISTRATEUR or not nouvelle_activite)
    )
    if retire_admin_actif and _admins_actifs(entreprise, exclure=appartenance) == 0:
        raise ValidationError({"role": "L'entreprise doit conserver au moins un administrateur actif."})

    appartenance.role = nouveau_role
    appartenance.active = nouvelle_activite
    appartenance.save(update_fields=["role", "active", "date_modification"])
    return appartenance


def valider_role(role):
    if role not in {ROLE_ADMINISTRATEUR, ROLE_GERANT, ROLE_VENDEUR}:
        raise ValidationError({"role": "Rôle d'entreprise invalide."})


@transaction.atomic
def creer_entreprise_avec_administrateur(*, donnees_entreprise, administrateur_id=None, nouvel_administrateur=None):
    """Crée le tenant et son premier administrateur dans une transaction unique."""
    User = get_user_model()
    if bool(administrateur_id) == bool(nouvel_administrateur):
        raise ValidationError({"administrateur": "Désignez un compte existant ou fournissez les données du nouvel administrateur."})
    entreprise = Entreprise.objects.create(**donnees_entreprise)
    if nouvel_administrateur:
        donnees = dict(nouvel_administrateur)
        mot_de_passe = donnees.pop("password", None)
        if not mot_de_passe:
            raise ValidationError({"password": "Le mot de passe initial est requis pour un nouveau compte."})
        utilisateur = User(**donnees)
        try:
            validate_password(mot_de_passe, user=utilisateur)
        except DjangoValidationError as erreur:
            raise ValidationError({"password": list(erreur.messages)}) from erreur
        utilisateur.set_password(mot_de_passe)
        utilisateur.is_staff = False
        utilisateur.is_superuser = False
        utilisateur.save()
    else:
        utilisateur = User.objects.select_for_update().filter(pk=administrateur_id, is_active=True, is_superuser=False).first()
        if utilisateur is None:
            raise ValidationError({"administrateur_id": "Compte actif ordinaire introuvable."})
    if AppartenanceEntreprise.objects.filter(utilisateur=utilisateur, entreprise=entreprise).exists():
        raise ValidationError({"administrateur": "Ce compte possède déjà une appartenance à cette entreprise."})
    appartenance = AppartenanceEntreprise.objects.create(
        utilisateur=utilisateur,
        entreprise=entreprise,
        role=ROLE_ADMINISTRATEUR,
        active=True,
    )
    return entreprise, appartenance


@transaction.atomic
def creer_membre(*, entreprise_id, donnees, autoriser_admin=False, active=True):
    """Ajoute un membre sans accepter d'entreprise ni de privilège global du client."""
    entreprise = Entreprise.objects.select_for_update().filter(pk=entreprise_id, active=True).first()
    if entreprise is None:
        raise NotFound("Entreprise active introuvable.")
    role = donnees.get("role")
    valider_role(role)
    if role == ROLE_ADMINISTRATEUR and not autoriser_admin:
        raise PermissionDenied("Seule la plateforme peut désigner un administrateur d'entreprise.")

    User = get_user_model()
    utilisateur_id = donnees.get("utilisateur_id")
    nouvel_utilisateur = donnees.get("nouvel_utilisateur")
    if bool(utilisateur_id) == bool(nouvel_utilisateur):
        raise ValidationError({"utilisateur": "Désignez un compte existant ou fournissez un nouveau compte."})
    if nouvel_utilisateur:
        champs = dict(nouvel_utilisateur)
        mot_de_passe = champs.pop("password", None)
        if not mot_de_passe:
            raise ValidationError({"password": "Le mot de passe initial est requis."})
        utilisateur = User(**champs)
        try:
            validate_password(mot_de_passe, user=utilisateur)
        except DjangoValidationError as erreur:
            raise ValidationError({"password": list(erreur.messages)}) from erreur
        utilisateur.set_password(mot_de_passe)
        utilisateur.is_staff = False
        utilisateur.is_superuser = False
        utilisateur.save()
    else:
        utilisateur = User.objects.select_for_update().filter(pk=utilisateur_id, is_active=True, is_superuser=False).first()
        if utilisateur is None:
            raise ValidationError({"utilisateur_id": "Compte actif ordinaire introuvable."})

    if AppartenanceEntreprise.objects.filter(entreprise=entreprise, utilisateur=utilisateur).exists():
        raise ValidationError({"utilisateur": "Ce compte possède déjà une appartenance à cette entreprise."})
    admin_actif_cree = role == ROLE_ADMINISTRATEUR and active and utilisateur.is_active
    if not admin_actif_cree and _admins_actifs(entreprise) == 0:
        raise ValidationError({"role": "L'entreprise doit conserver au moins un administrateur actif."})
    return AppartenanceEntreprise.objects.create(entreprise=entreprise, utilisateur=utilisateur, role=role, active=active)


@transaction.atomic
def modifier_statut_utilisateur(*, utilisateur_id, active):
    """Désactive un compte global seulement si chaque tenant garde un admin actif."""
    User = get_user_model()
    utilisateur = User.objects.select_for_update().filter(pk=utilisateur_id).first()
    if utilisateur is None:
        raise NotFound("Utilisateur introuvable.")
    if utilisateur.is_active and not active:
        appartenances_admin = list(
            AppartenanceEntreprise.objects.filter(
                utilisateur=utilisateur,
                role=ROLE_ADMINISTRATEUR,
                active=True,
            ).values_list("entreprise_id", flat=True)
        )
        entreprises = list(
            Entreprise.objects.select_for_update()
            .filter(pk__in=appartenances_admin)
            .order_by("pk")
        )
        for entreprise in entreprises:
            if _admins_actifs(entreprise) <= 1:
                raise ValidationError({"is_active": "La désactivation laisserait une entreprise sans administrateur actif."})
    utilisateur.is_active = active
    utilisateur.save(update_fields=["is_active"])
    return utilisateur
