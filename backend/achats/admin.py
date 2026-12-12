from django.contrib import admin
from .models import Achat, LigneAchat, PaiementAchat


class LigneAchatInline(admin.TabularInline):
    model = LigneAchat
    extra = 1


class PaiementAchatInline(admin.TabularInline):
    model = PaiementAchat
    extra = 0
    readonly_fields = ('date_paiement',)


@admin.register(Achat)
class AchatAdmin(admin.ModelAdmin):

    list_display = (
        'numero',
        'fournisseur',
        'date_achat',
        'montant_total',
        'montant_paye',
        'reste_a_payer',
        'statut',
        'mode_paiement',
    )

    search_fields = (
        'numero',
        'fournisseur__nom',
    )

    list_filter = (
        'mode_paiement',
        'date_achat',
    )

    inlines = [
        LigneAchatInline,
        PaiementAchatInline,
    ]

    readonly_fields = (
        'numero',
        'date_achat',
        'montant_paye',
        'reste_a_payer',
        'statut',
    )

    ordering = ('-date_achat',)


@admin.register(PaiementAchat)
class PaiementAchatAdmin(admin.ModelAdmin):

    list_display = (
        'achat',
        'montant',
        'mode_paiement',
        'date_paiement',
    )

    search_fields = (
        'achat__numero',
        'achat__fournisseur__nom',
    )

    list_filter = (
        'mode_paiement',
        'date_paiement',
    )

    readonly_fields = ('date_paiement',)

    ordering = ('-date_paiement',)