from django.db import transaction

from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import ValidationError

from .models import Achat, PaiementAchat
from .serializers import AchatSerializer, PaiementAchatSerializer
from stocks.models import MouvementStock
from articles.models import Article


class AchatViewSet(viewsets.ModelViewSet):

    queryset = Achat.objects.select_related(
        "fournisseur"
    ).prefetch_related(
        "lignes__article"
    ).all()

    serializer_class = AchatSerializer

    permission_classes = [AllowAny]

    http_method_names = [
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "head",
        "options",
    ]

    @transaction.atomic
    def perform_destroy(self, instance):
        # Empêcher la suppression d'un achat ayant des paiements
        if instance.paiements.exists():
            raise ValidationError({
                "paiement": (
                    "Impossible de supprimer cet achat : "
                    "il possède déjà un historique de paiements."
                )
            })

        # Récupérer les quantités achetées
        quantites = {}

        for ligne in instance.lignes.all():

            article_id = ligne.article_id

            quantites[article_id] = (
                quantites.get(article_id, 0)
                + ligne.quantite
            )

        # Verrouiller les articles concernés
        articles = Article.objects.select_for_update().filter(
            id__in=quantites.keys()
        )

        articles_dict = {
            article.id: article for article in articles
        }

        # Vérifier le stock disponible
        for article_id, quantite in quantites.items():

            article = articles_dict.get(article_id)

            if article is None:
                raise ValidationError(
                    "Un article de cet achat est introuvable."
                )

            if article.stock_disponible < quantite:

                raise ValidationError({
                    "stock": (
                        f"Impossible de supprimer cet achat : "
                        f"stock insuffisant pour {article.nom}. "
                        f"Stock disponible : {article.stock_disponible}, "
                        f"quantité à retirer : {quantite}."
                    )
                })

        # Créer les sorties de correction
        for article_id, quantite in quantites.items():

            MouvementStock.objects.create(
                article=articles_dict[article_id],
                type_mouvement="SORTIE",
                quantite=quantite,
                motif=f"Suppression achat {instance.numero}"
            )

        # Supprimer l'achat
        instance.delete()
        
class PaiementAchatViewSet(viewsets.ModelViewSet):

    queryset = PaiementAchat.objects.select_related(
        "achat",
        "achat__fournisseur"
    ).all()

    serializer_class = PaiementAchatSerializer

    permission_classes = [AllowAny]

    http_method_names = [
        "get",
        "post",
        "head",
        "options",
    ]

    def get_queryset(self):
        queryset = super().get_queryset()

        achat_id = self.request.query_params.get("achat")

        if achat_id:
            queryset = queryset.filter(achat_id=achat_id)

        return queryset