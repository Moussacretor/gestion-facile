from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import ValidationError as ApiValidationError

from .models import AppartenanceEntreprise, Entreprise
from .services import creer_membre, modifier_appartenance, modifier_statut_utilisateur


class AdministrationPlateformeUniquement:
    """Réserve l'administration globale aux superadministrateurs Django."""

    def has_module_permission(self, request):
        return bool(request.user.is_active and request.user.is_superuser)

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_add_permission(self, request):
        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_delete_permission(self, request, obj=None):
        # Les enregistrements sont désactivés pour préserver les traces et relations.
        return False


@admin.register(Entreprise)
class EntrepriseAdmin(AdministrationPlateformeUniquement, admin.ModelAdmin):
    list_display = ("nom", "active", "date_creation", "date_modification")
    list_filter = ("active",)
    search_fields = ("nom",)
    readonly_fields = ("date_creation", "date_modification")
    ordering = ("nom", "id")
    list_per_page = 50

    def has_add_permission(self, request):
        # La création passe par l'API transactionnelle qui exige un premier administrateur.
        return False


@admin.register(AppartenanceEntreprise)
class AppartenanceEntrepriseAdmin(AdministrationPlateformeUniquement, admin.ModelAdmin):
    list_display = (
        "utilisateur",
        "entreprise",
        "role",
        "active",
        "date_creation",
        "date_modification",
    )
    list_filter = ("role", "entreprise", "active")
    search_fields = (
        "entreprise__nom",
        "utilisateur__username",
        "utilisateur__email",
    )
    readonly_fields = ("date_creation", "date_modification")
    autocomplete_fields = ("utilisateur", "entreprise")
    list_select_related = ("utilisateur", "entreprise")
    ordering = ("entreprise__nom", "utilisateur__username")
    list_per_page = 50

    def get_readonly_fields(self, request, obj=None):
        champs = ["date_creation", "date_modification"]
        if obj is not None:
            # Une appartenance historique ne peut pas être déplacée vers un autre tenant.
            champs.extend(["utilisateur", "entreprise"])
        return champs

    def save_model(self, request, obj, form, change):
        """Réutilise les contrôles transactionnels afin que l'admin Django ne les contourne pas."""
        try:
            if change:
                membre = modifier_appartenance(
                    appartenance_id=obj.pk,
                    entreprise_id=obj.entreprise_id,
                    role=obj.role,
                    active=obj.active,
                )
            else:
                membre = creer_membre(
                    entreprise_id=obj.entreprise_id,
                    donnees={"utilisateur_id": obj.utilisateur_id, "role": obj.role},
                    autoriser_admin=True,
                    active=obj.active,
                )
        except ApiValidationError as erreur:
            raise DjangoValidationError(erreur.detail) from erreur
        obj.pk = membre.pk


admin.site.unregister(get_user_model())


@admin.register(get_user_model())
class UtilisateurPlateformeAdmin(DjangoUserAdmin):
    """Applique aussi la règle du dernier admin aux désactivations depuis Django Admin."""

    def save_model(self, request, obj, form, change):
        if change and "is_active" in form.changed_data:
            try:
                modifier_statut_utilisateur(utilisateur_id=obj.pk, active=obj.is_active)
            except ApiValidationError as erreur:
                raise DjangoValidationError(erreur.detail) from erreur
        super().save_model(request, obj, form, change)
