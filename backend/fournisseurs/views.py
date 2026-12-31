from rest_framework import filters, viewsets
from rest_framework.exceptions import ValidationError
from utilisateurs.permissions import PermissionEntreprise, obtenir_appartenance_active
from utilisateurs.tenancy import filtrer_queryset_entreprise

from .models import Fournisseur
from .serializers import FournisseurSerializer


class FournisseurViewSet(viewsets.ModelViewSet):

    queryset = Fournisseur.objects.all()

    serializer_class = FournisseurSerializer

    permission_classes = [PermissionEntreprise]
    filter_backends = [filters.SearchFilter]
    search_fields = ["nom", "telephone", "email"]

    def get_queryset(self):
        """Restreint la recherche de fournisseurs au tenant actif en session."""
        appartenance = obtenir_appartenance_active(self.request)
        return filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )

    def perform_create(self, serializer):
        # L'entreprise n'est jamais choisie par le navigateur.
        appartenance = obtenir_appartenance_active(self.request)
        serializer.save(entreprise=appartenance.entreprise)

    def perform_destroy(self, instance):
        # Conserver le fournisseur référencé par les achats et leur historique financier.
        if instance.achats.exists():
            raise ValidationError({
                "achats": (
                    "Impossible de supprimer ce fournisseur : des achats "
                    "historiques y sont associés."
                )
            })
        super().perform_destroy(instance)

    http_method_names = [
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "head",
        "options",
    ]
