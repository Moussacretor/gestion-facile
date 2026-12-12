from django.contrib import admin
from .models import Article


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):

    list_display = (
        "reference",
        "nom",
        "unite",
        "prix_vente",
        "stock_disponible",
        "etat_stock",
        "stock_minimum",
        "est_un_service",
        "actif",
    )

    search_fields = (
        "reference",
        "nom",
    )

    list_filter = (
        "est_un_service",
        "actif",
        "unite",
    )

    readonly_fields = (
        "reference",
        "stock_disponible",
        "etat_stock",
        "date_creation",
        "date_modification",
    )

    ordering = ("nom",)

    @admin.display(description="Stock disponible")
    def stock_disponible(self, obj):
        return obj.stock_disponible

    @admin.display(description="État du stock")
    def etat_stock(self, obj):

        if obj.est_un_service:
            return "Non applicable"

        if obj.stock_disponible <= 0:
            return "Rupture"

        if obj.stock_disponible <= obj.stock_minimum:
            return "Stock faible"

        return "Normal"