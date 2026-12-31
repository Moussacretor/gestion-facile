from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError


from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import viewsets

from articles.models import Article
from .models import MouvementStock, Inventaire, LigneInventaire
from .serializers import (
    MouvementStockSerializer,
    InventaireSerializer,
    LigneInventaireSerializer,
)
from utilisateurs.permissions import PermissionEntreprise, obtenir_appartenance_active
from utilisateurs.tenancy import filtrer_queryset_entreprise

class MouvementStockViewSet(viewsets.ModelViewSet):
    queryset = MouvementStock.objects.select_related("article").all()
    serializer_class = MouvementStockSerializer
    permission_classes = [PermissionEntreprise]


    # Autoriser uniquement la consultation et la création.
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        """Un mouvement suit le tenant de son article parent."""
        appartenance = obtenir_appartenance_active(self.request)
        return filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )

    def perform_create(self, serializer):
        with transaction.atomic():
            appartenance = obtenir_appartenance_active(self.request)
            article = get_object_or_404(
                Article.objects.select_for_update().filter(
                    entreprise_id=appartenance.entreprise_id
                ),
                pk=serializer.validated_data["article"].pk,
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
    permission_classes = [PermissionEntreprise]

    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        """Ne retourne que les inventaires directement rattachés au tenant actif."""
        appartenance = obtenir_appartenance_active(self.request)
        return filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )

    @transaction.atomic
    def perform_create(self, serializer):
        appartenance = obtenir_appartenance_active(self.request)
        # Le même verrou protège le stock théorique contre une écriture simultanée.
        articles = list(Article.objects.select_for_update().filter(
            entreprise_id=appartenance.entreprise_id,
            actif=True,
            est_un_service=False
        ).order_by("id"))
        inventaire = serializer.save(entreprise=appartenance.entreprise)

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
        # get_object applique d'abord le queryset tenanté et les permissions objet.
        inventaire = self.get_object()
        # Le verrouillage conserve le filtre tenanté jusqu'à la lecture verrouillée.
        inventaire = self.get_queryset().select_for_update().get(pk=inventaire.pk)
        appartenance = obtenir_appartenance_active(request)
        if inventaire.entreprise_id != appartenance.entreprise_id:
            # Défense supplémentaire si l'entreprise active change pendant la requête.
            raise ValidationError("Cet inventaire ne relève pas de l'entreprise active.")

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

        # Détecter toute ligne incohérente avant de créer le premier mouvement.
        for ligne in lignes:
            if (
                ligne.inventaire_id != inventaire.pk
                or ligne.article.entreprise_id != inventaire.entreprise_id
            ):
                raise ValidationError(
                    "Une ligne d'inventaire référence un article d'une autre entreprise."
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
            entreprise_id=inventaire.entreprise_id,
            id__in=[ligne.article_id for ligne in lignes]
        ).order_by("id")

        articles_verrouilles = {
            article.id: article for article in articles
        }
        if len(articles_verrouilles) != len({ligne.article_id for ligne in lignes}):
            raise ValidationError(
                "Un article de l'inventaire n'appartient plus à son entreprise."
            )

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
    permission_classes = [PermissionEntreprise]

    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        appartenance = obtenir_appartenance_active(self.request)
        queryset = filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )

        inventaire_id = self.request.query_params.get("inventaire")

        if inventaire_id:
            try:
                identifiant = int(inventaire_id)
            except (TypeError, ValueError) as erreur:
                raise ValidationError({
                    "inventaire": "Identifiant d'inventaire invalide."
                }) from erreur
            if identifiant <= 0:
                raise ValidationError({
                    "inventaire": "Identifiant d'inventaire invalide."
                })
            queryset = queryset.filter(inventaire_id=identifiant)

        return queryset

    @transaction.atomic
    def perform_update(self, serializer):
        ligne = serializer.instance
        appartenance = obtenir_appartenance_active(self.request)
        # L'inventaire est verrouillé avant sa ligne, comme dans l'action valider.
        inventaire = get_object_or_404(
            Inventaire.objects.select_for_update().filter(
                entreprise_id=appartenance.entreprise_id
            ),
            pk=ligne.inventaire_id,
        )

        if inventaire.statut == "VALIDE":
            raise ValidationError(
                "Impossible de modifier un inventaire déjà validé."
            )

        ligne_verrouillee = get_object_or_404(
            LigneInventaire.objects.select_for_update().filter(
                inventaire_id=inventaire.pk
            ),
            pk=ligne.pk,
        )
        serializer.instance = ligne_verrouillee
        serializer.save()

