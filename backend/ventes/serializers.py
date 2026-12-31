from django.db import transaction
from rest_framework import serializers

from .models import Vente, LigneVente, PaiementVente
from articles.models import Article
from stocks.models import MouvementStock

from tresorerie.services import enregistrer_paiement_vente
from utilisateurs.tenancy import valider_meme_entreprise


class LigneVenteSerializer(serializers.ModelSerializer):

    article_nom = serializers.CharField(
        source="article.nom",
        read_only=True
    )

    sous_total = serializers.ReadOnlyField()

    class Meta:
        model = LigneVente
        fields = [
            "id",
            "article",
            "article_nom",
            "quantite",
            "prix_unitaire",
            "sous_total",
        ]
        read_only_fields = ["prix_unitaire", "sous_total"]
        
        
class PaiementVenteSerializer(serializers.ModelSerializer):

    class Meta:
        model = PaiementVente
        fields = [
            "id",
            "montant",
            "mode_paiement",
            "date_paiement",
            "observation",
        ]
        read_only_fields = ["id", "date_paiement"]


class VenteSerializer(serializers.ModelSerializer):

    cree_par = serializers.PrimaryKeyRelatedField(read_only=True)

    lignes = LigneVenteSerializer(many=True)
    paiements = PaiementVenteSerializer(many=True, read_only=True)

    client_nom = serializers.CharField(
        source="client.nom",
        read_only=True,
        allow_null=True
    )

    reste_a_payer = serializers.ReadOnlyField()
    statut = serializers.ReadOnlyField()

    class Meta:
        model = Vente
        fields = [
            "id",
            "numero",
            "cree_par",
            "client",
            "client_nom",
            "date_vente",
            "lignes",
            "paiements",
            "montant_total",
            "montant_paye",
            "reste_a_payer",
            "mode_paiement",
            "statut",
        ]

        read_only_fields = [
            "numero",
            "cree_par",
            "date_vente",
            "montant_total",
            "reste_a_payer",
            "statut",
        ]

    def to_internal_value(self, data):
        """Refuse explicitement toute tentative client de falsifier le créateur."""
        if "cree_par" in data or "cree_par_id" in data:
            raise serializers.ValidationError({
                "cree_par": "Le créateur est défini automatiquement par le serveur."
            })
        return super().to_internal_value(data)

    def validate(self, attrs):
        """Empêche d'associer un client et des articles de tenants différents."""
        client = attrs.get("client", self.instance.client if self.instance else None)
        lignes = attrs.get("lignes")
        if lignes is None and self.instance:
            articles = [ligne.article for ligne in self.instance.lignes.select_related("article")]
        else:
            articles = [ligne["article"] for ligne in (lignes or [])]
        valider_meme_entreprise(self.instance, client, *articles)
        return attrs

    @transaction.atomic
    def create(self, validated_data):

        lignes_data = validated_data.pop("lignes")

        if not lignes_data:
            raise serializers.ValidationError(
                {"lignes": "Une vente doit contenir au moins un article."}
            )

        montant_paye = validated_data.get("montant_paye", 0)
        # Le ViewSet pourra injecter l'entreprise sans l'exposer dans le payload client.
        valider_meme_entreprise(
            validated_data.get("entreprise"),
            validated_data.get("client"),
            *(ligne["article"] for ligne in lignes_data),
        )

        # Vérifier les doublons
        articles_ids = [ligne["article"].id for ligne in lignes_data]

        if len(articles_ids) != len(set(articles_ids)):
            raise serializers.ValidationError(
                {"lignes": "Un article ne doit apparaître qu'une seule fois."}
            )

        # Verrouiller les articles pendant la vente
        articles = Article.objects.select_for_update().filter(
            id__in=articles_ids
        )

        articles_dict = {article.id: article for article in articles}

        montant_total = 0

        for ligne in lignes_data:

            article = articles_dict.get(ligne["article"].id)
            quantite = ligne["quantite"]

            if article is None:
                raise serializers.ValidationError(
                    {"article": "Article introuvable."}
                )

            if not article.actif:
                raise serializers.ValidationError(
                    {"article": f"{article.nom} est désactivé."}
                )

            if article.est_un_service:
                raise serializers.ValidationError(
                    {"article": f"{article.nom} est un service."}
                )

            if quantite <= 0:
                raise serializers.ValidationError(
                    {"quantite": "La quantité doit être supérieure à zéro."}
                )

            if article.stock_disponible < quantite:
                raise serializers.ValidationError(
                    {
                        "stock": (
                            f"Stock insuffisant pour {article.nom}. "
                            f"Disponible : {article.stock_disponible}."
                        )
                    }
                )

            ligne["article"] = article
            ligne["prix_unitaire"] = article.prix_vente

            montant_total += quantite * article.prix_vente

        if montant_paye < 0 or montant_paye > montant_total:
            raise serializers.ValidationError(
                {
                    "montant_paye": (
                        "Le montant payé doit être compris entre 0 "
                        "et le montant total."
                    )
                }
            )

        # Créer la vente
        vente = Vente.objects.create(
            montant_total=montant_total,
            **validated_data
        )
        
        # Enregistrer le paiement initial
        if montant_paye > 0:

            paiement = PaiementVente.objects.create(
                vente=vente,
                montant=montant_paye,
                mode_paiement=vente.mode_paiement,
                observation="Paiement initial à la création de la vente"
            )

            # Le service relie ce paiement à une entrée et empêche le double enregistrement.
            enregistrer_paiement_vente(paiement)

        # Créer les lignes et les sorties de stock
        for ligne in lignes_data:

            LigneVente.objects.create(
                vente=vente,
                **ligne
            )

            MouvementStock.objects.create(
                article=ligne["article"],
                type_mouvement="SORTIE",
                quantite=ligne["quantite"],
                motif=f"Vente {vente.numero}"
            )

        return vente
    
    @transaction.atomic
    def update(self, instance, validated_data):

        # Verrouiller la vente pendant la modification
        vente = Vente.objects.select_for_update().get(
            pk=instance.pk
        )

        # Empêcher la modification du montant déjà encaissé
        if "montant_paye" in validated_data:
            raise serializers.ValidationError({
                "montant_paye": (
                    "Le montant déjà encaissé ne peut pas être modifié."
                )
            })

        lignes_data = validated_data.pop("lignes", None)

        # Modifier les informations générales
        vente.client = validated_data.get(
            "client",
            vente.client
        )

        vente.mode_paiement = validated_data.get(
            "mode_paiement",
            vente.mode_paiement
        )

        # Si les lignes ne sont pas envoyées,
        # conserver les anciennes lignes
        if lignes_data is None:
            vente.save()
            return vente

        if not lignes_data:
            raise serializers.ValidationError({
                "lignes": "Une vente doit contenir au moins un article."
            })

        # Vérifier les doublons
        articles_ids = [
            ligne["article"].id
            for ligne in lignes_data
        ]

        if len(articles_ids) != len(set(articles_ids)):
            raise serializers.ValidationError({
                "lignes": "Un article ne doit apparaître qu'une seule fois."
            })

        # Récupérer les anciennes lignes
        anciennes_lignes = list(
            vente.lignes.select_related("article").all()
        )

        anciennes_quantites = {}

        for ligne in anciennes_lignes:
            article_id = ligne.article_id

            anciennes_quantites[article_id] = (
                anciennes_quantites.get(article_id, 0)
                + ligne.quantite
            )

        # Verrouiller les articles concernés
        tous_articles_ids = set(articles_ids) | set(
            anciennes_quantites.keys()
        )

        articles = Article.objects.select_for_update().filter(
            id__in=tous_articles_ids
        )

        articles_dict = {
            article.id: article
            for article in articles
        }

        montant_total = 0

        nouvelles_lignes = []

        for ligne in lignes_data:

            article = articles_dict.get(
                ligne["article"].id
            )

            if article is None:
                raise serializers.ValidationError({
                    "article": "Article introuvable."
                })

            if not article.actif:
                raise serializers.ValidationError({
                    "article": f"{article.nom} est désactivé."
                })

            if article.est_un_service:
                raise serializers.ValidationError({
                    "article": f"{article.nom} est un service."
                })

            quantite = ligne["quantite"]

            if quantite <= 0:
                raise serializers.ValidationError({
                    "quantite": "La quantité doit être supérieure à zéro."
                })

            # Stock disponible + ancienne quantité vendue
            stock_reel = (
                article.stock_disponible
                + anciennes_quantites.get(article.id, 0)
            )

            if quantite > stock_reel:
                raise serializers.ValidationError({
                    "stock": (
                        f"Stock insuffisant pour {article.nom}. "
                        f"Disponible après correction : {stock_reel}."
                    )
                })

            prix_unitaire = article.prix_vente

            montant_total += quantite * prix_unitaire

            nouvelles_lignes.append({
                "article": article,
                "quantite": quantite,
                "prix_unitaire": prix_unitaire,
            })

        # Ne pas réduire le total sous le montant encaissé
        if montant_total < vente.montant_paye:
            raise serializers.ValidationError({
                "montant_total": (
                    "Le nouveau montant total ne peut pas être "
                    "inférieur au montant déjà encaissé."
                )
            })

        # Restaurer les anciennes quantités dans le stock
        for ligne in anciennes_lignes:

            MouvementStock.objects.create(
                article=ligne.article,
                type_mouvement="ENTREE",
                quantite=ligne.quantite,
                motif=f"Correction de la vente {vente.numero}"
            )

        # Supprimer les anciennes lignes de vente
        vente.lignes.all().delete()

        # Enregistrer les nouvelles lignes et sorties de stock
        for ligne in nouvelles_lignes:

            LigneVente.objects.create(
                vente=vente,
                **ligne
            )

            MouvementStock.objects.create(
                article=ligne["article"],
                type_mouvement="SORTIE",
                quantite=ligne["quantite"],
                motif=f"Modification de la vente {vente.numero}"
            )

        # Mettre à jour le montant total
        vente.montant_total = montant_total
        vente.save()

        return vente
    
    
class EncaissementSerializer(serializers.Serializer):

    montant = serializers.DecimalField(
        max_digits=12,
        decimal_places=0,
        min_value=1
    )

    mode_paiement = serializers.ChoiceField(
        choices=Vente.MODES_PAIEMENT
    )

    observation = serializers.CharField(
        required=False,
        allow_blank=True
    )
