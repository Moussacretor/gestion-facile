from django.contrib import admin
from .models import CompteTresorerie, MouvementTresorerie


@admin.register(CompteTresorerie)
class CompteTresorerieAdmin(admin.ModelAdmin):

    list_display = (
        "nom",
        "type_compte",
        "solde",
        "actif",
    )

    list_filter = (
        "type_compte",
        "actif",
    )

    search_fields = (
        "nom",
    )


@admin.register(MouvementTresorerie)
class MouvementTresorerieAdmin(admin.ModelAdmin):

    list_display = (
        "date_mouvement",
        "compte",
        "type_mouvement",
        "montant",
        "libelle",
    )

    list_filter = (
        "type_mouvement",
        "compte",
        "date_mouvement",
    )

    search_fields = (
        "libelle",
    )

    readonly_fields = (
        "date_mouvement",
    )

# Register your models here.
