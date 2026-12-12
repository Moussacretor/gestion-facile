from django.contrib import admin
from django.urls import path, include

from rest_framework.routers import DefaultRouter

from articles.views import ArticleViewSet

from clients.views import ClientViewSet

from ventes.views import VenteViewSet
from achats.views import AchatViewSet, PaiementAchatViewSet
from fournisseurs.views import FournisseurViewSet


from stocks.views import (
    MouvementStockViewSet,
    InventaireViewSet,
    LigneInventaireViewSet,
)

router = DefaultRouter()

router.register("articles", ArticleViewSet, basename="article")

router.register(
    "mouvements-stock",
    MouvementStockViewSet,
    basename="mouvement-stock"
)
router.register("inventaires", InventaireViewSet, basename="inventaire")

router.register(
    "lignes-inventaire",
    LigneInventaireViewSet,
    basename="ligne-inventaire"
)

router.register(
    "ventes", 
    VenteViewSet, 
    basename="vente"
)

router.register(
    "achats", 
    AchatViewSet, 
    basename="achat"
)

router.register(
    "paiements-achats",
    PaiementAchatViewSet,
    basename="paiement-achat"
)

router.register(
    "fournisseurs", 
    FournisseurViewSet, 
    basename="fournisseur"
)


router.register(
    "clients", 
    ClientViewSet, 
    basename="client"
)


urlpatterns = [
path("admin/", admin.site.urls),
path("api/", include(router.urls)),
]
