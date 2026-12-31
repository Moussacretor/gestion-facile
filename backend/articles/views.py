from django.db.models import ProtectedError
from rest_framework import filters, viewsets
from rest_framework.exceptions import ValidationError
from utilisateurs.permissions import PermissionEntreprise
from utilisateurs.tenancy import filtrer_queryset_entreprise
from utilisateurs.permissions import obtenir_appartenance_active

from .models import Article
from .serializers import ArticleSerializer


class ArticleViewSet(viewsets.ModelViewSet):
    queryset = Article.objects.prefetch_related(
        "mouvements_stock"
    ).all()

    serializer_class = ArticleSerializer
    permission_classes = [PermissionEntreprise]
    filter_backends = [filters.SearchFilter]
    search_fields = ["reference", "nom"]

    def get_queryset(self):
        """Ne publie que les articles de l'entreprise active en session."""
        appartenance = obtenir_appartenance_active(self.request)
        return filtrer_queryset_entreprise(
            super().get_queryset(),
            appartenance.entreprise_id if appartenance else None,
        )

    def perform_create(self, serializer):
        # Le tenant provient de l'appartenance validée, jamais du payload client.
        appartenance = obtenir_appartenance_active(self.request)
        serializer.save(entreprise=appartenance.entreprise)

    def perform_destroy(self, instance):
        """Préserve l'historique en traduisant les références protégées en erreur métier."""
        try:
            instance.delete()
        except ProtectedError as erreur:
            # Les mouvements et documents liés doivent rester consultables et traçables.
            raise ValidationError(
                "Impossible de supprimer cet article, car il est utilisé dans "
                "l'historique des stocks ou des opérations commerciales."
            ) from erreur
