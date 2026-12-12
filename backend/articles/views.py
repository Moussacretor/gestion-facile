from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from .models import Article
from .serializers import ArticleSerializer


class ArticleViewSet(viewsets.ModelViewSet):
    queryset = Article.objects.prefetch_related(
        "mouvements_stock"
    ).all()

    serializer_class = ArticleSerializer
    permission_classes = [AllowAny]