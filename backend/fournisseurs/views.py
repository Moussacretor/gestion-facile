from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from .models import Fournisseur
from .serializers import FournisseurSerializer


class FournisseurViewSet(viewsets.ModelViewSet):

    queryset = Fournisseur.objects.all()

    serializer_class = FournisseurSerializer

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