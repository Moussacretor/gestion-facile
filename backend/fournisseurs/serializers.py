from rest_framework import serializers
from .models import Fournisseur


class FournisseurSerializer(serializers.ModelSerializer):

    class Meta:
        model = Fournisseur

        fields = [
            "id",
            "nom",
            "telephone",
            "email",
            "adresse",
            "date_creation",
        ]

        read_only_fields = ["id", "date_creation"]