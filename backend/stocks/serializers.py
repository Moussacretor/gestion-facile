from rest_framework import serializers
from .models import MouvementStock, Inventaire, LigneInventaire

class MouvementStockSerializer(serializers.ModelSerializer):
    article_nom = serializers.CharField(
    source="article.nom",
    read_only=True
    )
    article_reference = serializers.CharField(
    source="article.reference",
    read_only=True
    )
    type_mouvement_libelle = serializers.CharField(
    source="get_type_mouvement_display",
    read_only=True
    )


    class Meta:
        model = MouvementStock
        fields = [
            "id",
            "article",
            "article_nom",
            "article_reference",
            "type_mouvement",
            "type_mouvement_libelle",
            "quantite",
            "motif",
            "date_mouvement",
        ]
        read_only_fields = [
            "id",
            "date_mouvement",
            "article_nom",
            "article_reference",
            "type_mouvement_libelle",
        ]

    def validate_quantite(self, valeur):
        if isinstance(valeur, bool) or not isinstance(valeur, int):
            raise serializers.ValidationError(
                "La quantité doit être un nombre entier."
            )

        if valeur <= 0:
            raise serializers.ValidationError(
                "La quantité doit être supérieure à zéro."
            )

        return valeur

    def validate(self, donnees):
        type_mouvement = donnees.get("type_mouvement")
        article = donnees.get("article")
        quantite = donnees.get("quantite")

        if article is not None and not article.actif:
            raise serializers.ValidationError({
                "article": "Impossible d'effectuer un mouvement de stock pour un article désactivé."
            })

        if (
            type_mouvement == "SORTIE"
            and article is not None
            and quantite is not None
        ):
            stock_disponible = article.stock_disponible

            if quantite > stock_disponible:
                raise serializers.ValidationError({
                    "quantite": (
                        f"Stock insuffisant. "
                        f"Stock disponible : {stock_disponible}."
                    )
                })

        return donnees


class LigneInventaireSerializer(serializers.ModelSerializer):
    article_nom = serializers.CharField(
    source="article.nom",
    read_only=True
    )


    article_reference = serializers.CharField(
        source="article.reference",
        read_only=True
    )

    ecart = serializers.IntegerField(read_only=True)

    class Meta:
        model = LigneInventaire
        fields = [
            "id",
            "article",
            "article_nom",
            "article_reference",
            "stock_theorique",
            "quantite_comptee",
            "ecart",
        ]
        read_only_fields = [
            "id",
            "article_nom",
            "article_reference",
            "stock_theorique",
            "ecart",
        ]

    def validate(self, donnees):
        """Une ligne ne peut associer qu'un article du tenant de son inventaire."""
        article = donnees.get("article")
        if article is None and self.instance is not None:
            article = self.instance.article
        if (
            self.instance is not None
            and article is not None
            and article.entreprise_id != self.instance.inventaire.entreprise_id
        ):
            raise serializers.ValidationError({
                "article": "L'article doit appartenir à l'entreprise de l'inventaire."
            })
        return donnees

    def validate_quantite_comptee(self, valeur):
        if valeur is None:
            raise serializers.ValidationError(
                "Veuillez saisir la quantité réellement comptée."
            )

        if isinstance(valeur, bool) or not isinstance(valeur, int):
            raise serializers.ValidationError(
                "La quantité doit être un nombre entier."
            )

        if valeur < 0:
            raise serializers.ValidationError(
                "La quantité ne peut pas être négative."
            )

        return valeur


class InventaireSerializer(serializers.ModelSerializer):
    lignes = LigneInventaireSerializer(many=True, read_only=True)


    nombre_articles = serializers.SerializerMethodField()

    class Meta:
        model = Inventaire
        fields = [
            "id",
            "nom",
            "statut",
            "date_creation",
            "date_validation",
            "nombre_articles",
            "lignes",
        ]
        read_only_fields = [
            "id",
            "statut",
            "date_creation",
            "date_validation",
            "nombre_articles",
            "lignes",
        ]

    def get_nombre_articles(self, inventaire):
        return inventaire.lignes.count()

