from django.contrib import admin
from .models import Vente, LigneVente, PaiementVente

class LigneVenteInline(admin.TabularInline):
    model = LigneVente
    extra = 0
    can_delete = False

    readonly_fields = (
        "article",
        "quantite",
        "prix_unitaire",
        "sous_total",
    )

    def has_add_permission(self, request, obj=None):
        return False

class PaiementVenteInline(admin.TabularInline):

    model = PaiementVente
    extra = 0
    can_delete = False

    fields = (
        "montant",
        "mode_paiement",
        "date_paiement",
        "observation",
    )

    readonly_fields = (
        "date_paiement",
    )

    def has_add_permission(self, request, obj=None):
        return False

@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):

    list_display = (
        "numero",
        "cree_par",
        "client",
        "date_vente",
        "montant_total",
        "montant_paye",
        "reste_a_payer",
        "statut",
        "mode_paiement",
    )

    search_fields = ("numero", "client__nom")

    list_filter = (
        "mode_paiement",
        "date_vente",
    )

    readonly_fields = (
        "numero",
        "cree_par",
        "client",
        "date_vente",
        "montant_total",
        "montant_paye",
        "reste_a_payer",
        "statut",
        "mode_paiement",
    )

    inlines = [
        LigneVenteInline,
        PaiementVenteInline,
    ]
    ordering = ("-date_vente",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
