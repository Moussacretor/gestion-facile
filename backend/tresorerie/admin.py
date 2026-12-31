from django.contrib import admin
from .models import CompteTresorerie, MouvementTresorerie


@admin.register(CompteTresorerie)
class CompteTresorerieAdmin(admin.ModelAdmin):

    list_display = (
        "nom",
        "type_compte",
        "solde_calcule",
        "actif",
    )

    list_filter = (
        "type_compte",
        "actif",
    )

    search_fields = (
        "nom",
    )

    readonly_fields = ("solde", "solde_initial", "date_creation")


@admin.register(MouvementTresorerie)
class MouvementTresorerieAdmin(admin.ModelAdmin):

    list_display = (
        "date_mouvement",
        "compte",
        "type_mouvement",
        "montant",
        "origine",
        "libelle",
        "reference",
    )

    list_filter = (
        "type_mouvement",
        "origine",
        "compte",
        "date_mouvement",
    )

    search_fields = (
        "libelle",
        "reference",
    )

    # Le journal est immuable depuis l’administration ; les corrections passent par une annulation auditée.
    readonly_fields = (
        "compte",
        "type_mouvement",
        "montant",
        "date_mouvement",
        "libelle",
        "origine",
        "reference",
        "transfert_id",
        "paiement_vente",
        "paiement_achat",
        "mouvement_origine",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

# Register your models here.
