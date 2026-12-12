from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError


from django.db import transaction
from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from articles.models import Article
from .models import MouvementStock, Inventaire, LigneInventaire
from .serializers import (
    MouvementStockSerializer,
    InventaireSerializer,
    LigneInventaireSerializer,
)

class MouvementStockViewSet(viewsets.ModelViewSet):
    queryset = MouvementStock.objects.select_related("article").all()
    serializer_class = MouvementStockSerializer
    permission_classes = [AllowAny]


    # Autoriser uniquement la consultation et la création.
    http_method_names = ["get", "post", "head", "options"]

    def perform_create(self, serializer):
        with transaction.atomic():

            article = serializer.validated_data["article"]

            # Verrouiller l'article pendant l'opération.
            article = Article.objects.select_for_update().get(
                pk=article.pk
            )

            type_mouvement = serializer.validated_data["type_mouvement"]
            quantite = serializer.validated_data["quantite"]

            # Vérifier que l'article est actif.
            if not article.actif:
                raise ValidationError(
                    "Impossible d'effectuer un mouvement "
                    "sur un article désactivé."
                )

            # Vérifier le stock disponible avant une sortie.
            if type_mouvement == "SORTIE":

                stock_disponible = article.stock_disponible

                if quantite > stock_disponible:
                    raise ValidationError(
                        f"Stock insuffisant. "
                        f"Stock disponible : {stock_disponible}."
                    )

            serializer.save(article=article)

class InventaireViewSet(viewsets.ModelViewSet):
    queryset = Inventaire.objects.prefetch_related(
    "lignes__article"
    ).all()


    serializer_class = InventaireSerializer
    permission_classes = [AllowAny]

    http_method_names = ["get", "post", "head", "options"]

    @transaction.atomic
    def perform_create(self, serializer):
        inventaire = serializer.save()

        articles = Article.objects.filter(
            actif=True,
            est_un_service=False
        )

        lignes = []

        for article in articles:
            lignes.append(
                LigneInventaire(
                    inventaire=inventaire,
                    article=article,
                    stock_theorique=article.stock_disponible
                )
            )

        LigneInventaire.objects.bulk_create(lignes)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def valider(self, request, pk=None):

        inventaire = Inventaire.objects.select_for_update().get(pk=pk)

        if inventaire.statut == "VALIDE":
            raise ValidationError(
                "Cet inventaire a déjà été validé."
            )

        lignes = list(
            inventaire.lignes.select_related("article").all()
        )

        if not lignes:
            raise ValidationError(
                "Impossible de valider un inventaire vide."
            )

        # Vérifier que toutes les quantités ont été comptées.
        for ligne in lignes:
            if ligne.quantite_comptee is None:
                raise ValidationError(
                    f"La quantité de l'article {ligne.article.nom} "
                    "n'a pas encore été comptée."
                )

        # Verrouiller tous les articles concernés.
        articles = Article.objects.select_for_update().filter(
            id__in=[ligne.article_id for ligne in lignes]
        ).order_by("id")

        articles_verrouilles = {
            article.id: article for article in articles
        }

        # Vérifier les mouvements effectués depuis la création.
        mouvements_recents = MouvementStock.objects.filter(
            article_id__in=articles_verrouilles.keys(),
            date_mouvement__gt=inventaire.date_creation
        )

        if mouvements_recents.exists():
            raise ValidationError(
                "Des mouvements de stock ont été effectués "
                "depuis la création de cet inventaire. "
                "Veuillez vérifier les stocks et créer un nouvel inventaire."
            )

        # Appliquer les corrections à partir du stock théorique.
        for ligne in lignes:

            article = articles_verrouilles[ligne.article_id]

            if not article.actif:
                raise ValidationError(
                    f"L'article {article.nom} est désactivé."
                )

            ecart = ligne.quantite_comptee - ligne.stock_theorique

            if ecart > 0:
                MouvementStock.objects.create(
                    article=article,
                    type_mouvement="ENTREE",
                    quantite=ecart,
                    motif=f"Correction inventaire : {inventaire.nom}"
                )

            elif ecart < 0:
                MouvementStock.objects.create(
                    article=article,
                    type_mouvement="SORTIE",
                    quantite=abs(ecart),
                    motif=f"Correction inventaire : {inventaire.nom}"
                )

        # Valider définitivement l'inventaire.
        inventaire.statut = "VALIDE"
        inventaire.date_validation = timezone.now()

        inventaire.save(
            update_fields=["statut", "date_validation"]
        )

        return Response({
            "message": "Inventaire validé et stock corrigé avec succès.",
            "inventaire": InventaireSerializer(inventaire).data
        })
class LigneInventaireViewSet(viewsets.ModelViewSet):

    queryset = LigneInventaire.objects.select_related(
        "article",
        "inventaire"
    ).all()

    serializer_class = LigneInventaireSerializer
    permission_classes = [AllowAny]

    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        queryset = super().get_queryset()

        inventaire_id = self.request.query_params.get("inventaire")

        if inventaire_id:
            queryset = queryset.filter(
                inventaire_id=inventaire_id
            )

        return queryset

    def perform_update(self, serializer):
        ligne = serializer.instance

        if ligne.inventaire.statut == "VALIDE":
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                "Impossible de modifier un inventaire déjà validé."
            )

        serializer.save()

