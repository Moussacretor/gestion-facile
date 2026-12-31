from rest_framework import filters, viewsets
from utilisateurs.permissions import PermissionEntreprise, obtenir_appartenance_active
from utilisateurs.tenancy import filtrer_queryset_entreprise

from .models import Client
from .serializers import ClientSerializer


class ClientViewSet(viewsets.ModelViewSet):

    queryset = Client.objects.all()
    serializer_class = ClientSerializer
    permission_classes = [PermissionEntreprise]
    filter_backends = [filters.SearchFilter]
    search_fields = ["nom", "telephone", "email"]

    def get_queryset(self):
        """Restreint la recherche de clients au tenant actif en session."""
        appartenance = obtenir_appartenance_active(self.request)
        return filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )

    def perform_create(self, serializer):
        # L'entreprise n'est jamais choisie par le navigateur.
        appartenance = obtenir_appartenance_active(self.request)
        serializer.save(entreprise=appartenance.entreprise)
