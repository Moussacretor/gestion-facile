from django.contrib import admin
from .models import MouvementStock, Inventaire, LigneInventaire

@admin.register(MouvementStock)
class MouvementStockAdmin(admin.ModelAdmin):

    list_display = (
        "article",
        "type_mouvement",
        "quantite",
        "motif",
        "date_mouvement",
    )

    list_filter = (
        "type_mouvement",
        "date_mouvement",
    )

    search_fields = (
        "article__nom",
        "article__reference",
        "motif",
    )

    readonly_fields = (
        "date_mouvement",
    )

    ordering = ("-date_mouvement",)

class LigneInventaireInline(admin.TabularInline):
    model = LigneInventaire
    extra = 1
    readonly_fields = ("stock_theorique", "ecart")

@admin.register(Inventaire)
class InventaireAdmin(admin.ModelAdmin):

    list_display = (
        "nom",
        "statut",
        "date_creation",
        "date_validation",
    )

    list_filter = (
        "statut",
        "date_creation",
    )

    search_fields = ("nom",)

    readonly_fields = (
        "date_creation",
        "date_validation",
    )

    inlines = (LigneInventaireInline,)


@admin.register(LigneInventaire)
class LigneInventaireAdmin(admin.ModelAdmin):


    list_display = (
        "inventaire",
        "article",
        "stock_theorique",
        "quantite_comptee",
        "ecart",
    )

    list_filter = (
        "inventaire",
    )

    search_fields = (
        "article__nom",
        "article__reference",
        "inventaire__nom",
    )

    readonly_fields = ("ecart",)

