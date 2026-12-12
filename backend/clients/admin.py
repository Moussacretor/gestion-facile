from django.contrib import admin
from .models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "nom",
        "telephone",
        "email",
        "adresse",
        "date_creation",
    )

    search_fields = (
        "nom",
        "telephone",
        "email",
    )

    list_filter = (
        "date_creation",
    )

    readonly_fields = (
        "date_creation",
    )

    ordering = ("nom",)