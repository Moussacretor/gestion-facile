from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from .models import CompteTresorerie, MouvementTresorerie
from .serializers import (
    AnnulationTresorerieSerializer,
    CompteTresorerieSerializer,
    MouvementTresorerieSerializer,
    TransfertTresorerieSerializer,
)
from utilisateurs.permissions import PermissionEntreprise, obtenir_appartenance_active
from utilisateurs.tenancy import filtrer_queryset_entreprise


class JournalTresoreriePagination(PageNumberPagination):
    """Limite la taille des pages pour garder le journal réactif sur mobile."""
    page_size = 50
    page_size_query_param = "taille"
    max_page_size = 200


class CompteTresorerieViewSet(viewsets.ModelViewSet):
    queryset = CompteTresorerie.objects.all()
    serializer_class = CompteTresorerieSerializer
    permission_classes = [PermissionEntreprise]
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        """Restreint les comptes au tenant validé dans la session."""
        appartenance = obtenir_appartenance_active(self.request)
        return filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )

    def perform_create(self, serializer):
        appartenance = obtenir_appartenance_active(self.request)
        serializer.save(entreprise=appartenance.entreprise)

    @action(detail=False, methods=["get"], url_path="resume")
    def resume(self, request):
        """Retourne les soldes et totaux directement agrégés depuis le journal."""
        comptes = list(self.get_queryset().order_by("type_compte"))
        appartenance = obtenir_appartenance_active(request)
        mouvements = filtrer_queryset_entreprise(
            MouvementTresorerie.objects.all(),
            appartenance.entreprise_id if appartenance else None,
        )
        totaux = mouvements.aggregate(
            entrees=Sum("montant", filter=Q(type_mouvement="ENTREE")),
            sorties=Sum("montant", filter=Q(type_mouvement="SORTIE")),
        )
        entrees = totaux["entrees"] or 0
        sorties = totaux["sorties"] or 0
        return Response({
            "comptes": CompteTresorerieSerializer(comptes, many=True).data,
            "solde_total": sum((compte.solde_calcule for compte in comptes), start=0),
            "total_entrees": entrees,
            "total_sorties": sorties,
        })


class MouvementTresorerieViewSet(viewsets.ModelViewSet):
    queryset = MouvementTresorerie.objects.select_related(
        "compte", "paiement_vente", "paiement_achat", "mouvement_origine"
    ).all()
    serializer_class = MouvementTresorerieSerializer
    permission_classes = [PermissionEntreprise]
    pagination_class = JournalTresoreriePagination
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        """Applique les filtres date, compte et type demandés par le journal."""
        appartenance = obtenir_appartenance_active(self.request)
        queryset = filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )
        compte = self.request.query_params.get("compte")
        type_mouvement = self.request.query_params.get("type")
        date_debut = self.request.query_params.get("date_debut")
        date_fin = self.request.query_params.get("date_fin")

        if compte:
            if not compte.isdigit():
                raise ValidationError({"compte": "Identifiant de compte invalide."})
            queryset = queryset.filter(compte_id=compte)
        if type_mouvement:
            if type_mouvement not in dict(MouvementTresorerie.TYPES_MOUVEMENT):
                raise ValidationError({"type": "Type d’opération invalide."})
            queryset = queryset.filter(type_mouvement=type_mouvement)
        if date_debut:
            date = self._lire_date_filtre("date_debut", date_debut)
            queryset = queryset.filter(date_mouvement__date__gte=date)
        if date_fin:
            date = self._lire_date_filtre("date_fin", date_fin)
            queryset = queryset.filter(date_mouvement__date__lte=date)
        return queryset

    def perform_create(self, serializer):
        """N'accepte qu'un compte appartenant à l'entreprise de session."""
        appartenance = obtenir_appartenance_active(self.request)
        compte = get_object_or_404(
            CompteTresorerie.objects.filter(entreprise=appartenance.entreprise),
            pk=serializer.validated_data["compte"].pk,
        )
        serializer.save(compte=compte)

    @staticmethod
    def _lire_date_filtre(nom_parametre, valeur):
        """Convertit une date de filtre en erreur API lisible si elle est invalide."""
        try:
            date = parse_date(valeur)
        except ValueError:
            date = None
        if date is None:
            raise ValidationError({nom_parametre: "Date attendue au format AAAA-MM-JJ."})
        return date

    @action(detail=True, methods=["post"], url_path="annuler")
    def annuler(self, request, pk=None):
        """Annule une opération autorisée en ajoutant une écriture inverse."""
        # Résout l'objet via DRF pour renvoyer un 404 propre si l'identifiant n'existe pas.
        mouvement = self.get_object()
        serializer = AnnulationTresorerieSerializer(
            data={},
            context={
                "mouvement_id": mouvement.pk,
                "request": request,
            },
        )
        serializer.is_valid(raise_exception=True)
        mouvement = serializer.save()
        return Response(
            MouvementTresorerieSerializer(mouvement).data,
            status=status.HTTP_201_CREATED,
        )


class TransfertTresorerieViewSet(viewsets.ViewSet):
    permission_classes = [PermissionEntreprise]
    http_method_names = ["post", "head", "options"]

    def create(self, request):
        """Valide puis enregistre le transfert atomique entre deux comptes."""
        serializer = TransfertTresorerieSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        mouvement = serializer.save()
        return Response(
            MouvementTresorerieSerializer(mouvement).data,
            status=status.HTTP_201_CREATED,
        )
