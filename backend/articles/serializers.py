from rest_framework import serializers
from .models import Article


class ArticleSerializer(serializers.ModelSerializer):
    stock_disponible = serializers.IntegerField(read_only=True)
    etat_stock = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = [
            "id",
            "reference",
            "nom",
            "unite",
            "est_un_service",
            "prix_vente",
            "cout_achat_initial",
            "stock_minimum",
            "stock_disponible",
            "etat_stock",
            "actif",
            "date_creation",
            "date_modification",
        ]

        read_only_fields = [
            "id",
            "reference",
            "stock_disponible",
            "etat_stock",
            "date_creation",
            "date_modification",
        ]

    def get_etat_stock(self, article):
        if article.est_un_service:
            return "Non applicable"

        stock = article.stock_disponible

        if stock <= 0:
            return "Rupture"

        if stock <= article.stock_minimum:
            return "Stock faible"

        return "Normal"