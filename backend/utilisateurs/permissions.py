from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import BasePermission

from .models import AppartenanceEntreprise, Entreprise


CLE_SESSION_ENTREPRISE = "entreprise_active_id"
ROLE_ADMINISTRATEUR = AppartenanceEntreprise.ADMINISTRATEUR
ROLE_GERANT = AppartenanceEntreprise.GERANT
ROLE_VENDEUR = AppartenanceEntreprise.VENDEUR
ROLES_ENTREPRISE = {ROLE_ADMINISTRATEUR, ROLE_GERANT, ROLE_VENDEUR}

# Les droits décrivent les actions DRF, pas seulement les verbes HTTP.
PERMISSIONS_PAR_ROLE = {
    ROLE_ADMINISTRATEUR: {
        "article": {"list", "retrieve", "create", "update", "partial_update", "destroy"},
        "mouvement-stock": {"list", "retrieve", "create"},
        "inventaire": {"list", "retrieve", "create", "valider"},
        "ligne-inventaire": {"list", "retrieve", "partial_update"},
        "vente": {"list", "retrieve", "create", "update", "partial_update", "destroy", "paiement", "facture"},
        "achat": {"list", "retrieve", "create", "update", "partial_update", "destroy"},
        "paiement-achat": {"list", "retrieve", "create"},
        "client": {"list", "retrieve", "create", "update", "partial_update", "destroy"},
        "fournisseur": {"list", "retrieve", "create", "update", "partial_update", "destroy"},
        "compte-tresorerie": {"list", "retrieve", "create", "update", "partial_update", "resume"},
        "mouvement-tresorerie": {"list", "retrieve", "create", "annuler"},
        "transfert-tresorerie": {"create"},
    },
    ROLE_GERANT: {
        "article": {"list", "retrieve", "create", "update", "partial_update", "destroy"},
        "mouvement-stock": {"list", "retrieve", "create"},
        "inventaire": {"list", "retrieve", "create", "valider"},
        "ligne-inventaire": {"list", "retrieve", "partial_update"},
        "vente": {"list", "retrieve", "create", "update", "partial_update", "destroy", "paiement", "facture"},
        "achat": {"list", "retrieve", "create", "update", "partial_update", "destroy"},
        "paiement-achat": {"list", "retrieve", "create"},
        "client": {"list", "retrieve", "create", "update", "partial_update", "destroy"},
        "fournisseur": {"list", "retrieve", "create", "update", "partial_update", "destroy"},
        "compte-tresorerie": {"list", "retrieve", "create", "update", "partial_update", "resume"},
        "mouvement-tresorerie": {"list", "retrieve", "create", "annuler"},
        "transfert-tresorerie": {"create"},
    },
    ROLE_VENDEUR: {
        "article": {"list", "retrieve"},
        "mouvement-stock": {"list", "retrieve"},
        "client": {"list", "retrieve", "create", "update", "partial_update"},
        "vente": {"list", "retrieve", "create", "paiement", "facture"},
    },
}


def obtenir_appartenance_active(request):
    """Retourne l'appartenance active correspondant à l'entreprise de session."""
    utilisateur = getattr(request, "user", None)
    entreprise_id = getattr(request, "session", {}).get(CLE_SESSION_ENTREPRISE)
    if not utilisateur or not utilisateur.is_authenticated or not entreprise_id:
        return None

    cache = getattr(request, "_appartenance_entreprise_cache", None)
    if cache is not None:
        return cache

    appartenance = (
        AppartenanceEntreprise.objects.select_related("entreprise")
        .filter(
            utilisateur=utilisateur,
            entreprise_id=entreprise_id,
            active=True,
            entreprise__active=True,
        )
        .first()
    )
    request._appartenance_entreprise_cache = appartenance
    return appartenance


def est_superadministrateur_plateforme(utilisateur):
    """Le statut global vient exclusivement du compte Django, jamais d'un rôle métier."""
    return bool(
        utilisateur
        and utilisateur.is_authenticated
        and utilisateur.is_active
        and utilisateur.is_superuser
    )


def nom_module_vue(vue):
    """Déduit le module API à partir du basename DRF ou du modèle du ViewSet."""
    basename = getattr(vue, "basename", None)
    if basename:
        return basename
    queryset = getattr(vue, "queryset", None)
    model = getattr(queryset, "model", None)
    return model._meta.model_name if model else None


class EstSuperAdministrateurPlateforme(BasePermission):
    """Réserve les futures API globales aux superutilisateurs Django actifs."""

    message = "Cette action est réservée au superadministrateur de la plateforme."

    def has_permission(self, request, view):
        return est_superadministrateur_plateforme(getattr(request, "user", None))


class PermissionEntreprise(BasePermission):
    # Le superadministrateur n'obtient aucun contournement implicite du tenant.
    # Il doit sélectionner une entreprise et y avoir une appartenance active.
    """Applique les droits du rôle dans l'entreprise active de la session."""

    message = "Vous ne disposez pas des droits requis dans cette entreprise."

    def has_permission(self, request, view):
        appartenance = obtenir_appartenance_active(request)
        if appartenance is None:
            return False
        module = nom_module_vue(view)
        action = getattr(view, "action", None)
        return action in PERMISSIONS_PAR_ROLE.get(appartenance.role, {}).get(module, set())

    def has_object_permission(self, request, view, obj):
        appartenance = obtenir_appartenance_active(request)
        if appartenance is None or not self.has_permission(request, view):
            return False

        entreprise_id = obtenir_entreprise_objet(obj)
        if entreprise_id != appartenance.entreprise_id:
            return False

        # Les vendeurs ne consultent et ne modifient que leurs propres ventes.
        if nom_module_vue(view) == "vente" and appartenance.role == ROLE_VENDEUR:
            return getattr(obj, "cree_par_id", None) == request.user.pk
        return True


class GestionMembresEntreprise(BasePermission):
    """Autorise la gestion des membres aux admins du tenant et à la plateforme."""

    message = "La gestion des membres est réservée aux administrateurs autorisés."

    def has_permission(self, request, view):
        utilisateur = getattr(request, "user", None)
        if est_superadministrateur_plateforme(utilisateur):
            return True
        appartenance = obtenir_appartenance_active(request)
        return bool(appartenance and appartenance.role == ROLE_ADMINISTRATEUR)


class AdministrateurEntrepriseActive(BasePermission):
    """Réserve la gestion tenantée des membres à l'administrateur actif du tenant."""

    message = "La gestion des membres est réservée à l'administrateur de l'entreprise active."

    def has_permission(self, request, view):
        appartenance = obtenir_appartenance_active(request)
        return bool(
            appartenance
            and appartenance.active
            and appartenance.role == ROLE_ADMINISTRATEUR
        )


class GestionPlateforme(BasePermission):
    """Point d'entrée distinct pour l'administration globale des entreprises."""

    message = "Cette action est réservée à l'administration de la plateforme."

    def has_permission(self, request, view):
        return est_superadministrateur_plateforme(getattr(request, "user", None))


def obtenir_entreprise_objet(objet):
    """Retrouve le tenant direct ou par le parent d'une ligne ou d'un paiement."""
    entreprise_id = getattr(objet, "entreprise_id", None)
    if entreprise_id is not None:
        return entreprise_id

    for relation in ("article", "vente", "achat", "inventaire", "compte"):
        parent = getattr(objet, relation, None)
        entreprise_id = getattr(parent, "entreprise_id", None)
        if entreprise_id is not None:
            return entreprise_id

    return None


def valider_champs_privileges_plateforme(donnees):
    """Bloque les champs globaux dans les payloads de gestion d'utilisateurs."""
    interdits = {"is_staff", "is_superuser", "role_plateforme"}
    champs_envoyes = interdits.intersection(donnees)
    if champs_envoyes:
        raise ValidationError({
            champ: "Ce privilège ne peut pas être modifié depuis l'API de gestion d'entreprise."
            for champ in sorted(champs_envoyes)
        })
    return donnees


def valider_role_attribuable(role, acteur, entreprise):
    """Réserve la désignation d'admins d'entreprise au superadministrateur plateforme."""
    if role not in ROLES_ENTREPRISE:
        raise ValidationError({"role": "Rôle d'entreprise invalide."})

    if est_superadministrateur_plateforme(acteur):
        return role

    appartenance = (
        AppartenanceEntreprise.objects.filter(
            utilisateur=acteur,
            entreprise=entreprise,
            active=True,
            entreprise__active=True,
            role=ROLE_ADMINISTRATEUR,
        )
        .first()
    )
    if appartenance is None:
        raise PermissionDenied("Seul l'administrateur de cette entreprise peut gérer ses membres.")
    if role == ROLE_ADMINISTRATEUR:
        raise PermissionDenied("Seul le superadministrateur plateforme peut désigner un administrateur d'entreprise.")
    return role
