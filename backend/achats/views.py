from django.db import transaction

from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from .models import Achat, PaiementAchat
from .serializers import AchatSerializer, PaiementAchatSerializer
from stocks.models import MouvementStock
from articles.models import Article
from utilisateurs.permissions import PermissionEntreprise, obtenir_appartenance_active
from utilisateurs.tenancy import filtrer_queryset_entreprise


class AchatViewSet(viewsets.ModelViewSet):

    queryset = Achat.objects.select_related(
        "fournisseur"
    ).prefetch_related(
        "lignes__article"
    ).all()

    serializer_class = AchatSerializer

    permission_classes = [PermissionEntreprise]

    def get_queryset(self):
        """Limite les achats consultables à l'entreprise active de la session."""
        appartenance = obtenir_appartenance_active(self.request)
        return filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )

    def perform_create(self, serializer):
        # La relation tenant est imposée par le serveur, pas par l'identifiant reçu.
        appartenance = obtenir_appartenance_active(self.request)
        serializer.save(entreprise=appartenance.entreprise)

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

        # Contrôler toutes les relations avant de corriger le moindre stock.
        lignes = list(instance.lignes.select_related("article"))
        if any(
            ligne.achat_id != instance.pk
            or ligne.article.entreprise_id != instance.entreprise_id
            for ligne in lignes
        ):
            raise ValidationError(
                "Une ligne de cet achat référence un article d'une autre entreprise."
            )

        # Récupérer les quantités achetées
        quantites = {}

        for ligne in lignes:

            article_id = ligne.article_id

            quantites[article_id] = (
                quantites.get(article_id, 0)
                + ligne.quantite
            )

        # Verrouiller les articles concernés
        articles = Article.objects.select_for_update().filter(
            entreprise_id=instance.entreprise_id,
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

    permission_classes = [PermissionEntreprise]

    http_method_names = [
        "get",
        "post",
        "head",
        "options",
    ]

    def get_queryset(self):
        appartenance = obtenir_appartenance_active(self.request)
        queryset = filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )

        achat_id = self.request.query_params.get("achat")

        if achat_id:
            queryset = queryset.filter(achat_id=achat_id)

        return queryset
