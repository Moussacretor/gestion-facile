from django.contrib import admin
from django.urls import path, include

from rest_framework.routers import DefaultRouter

from articles.views import ArticleViewSet

from clients.views import ClientViewSet

from ventes.views import VenteViewSet
from achats.views import AchatViewSet, PaiementAchatViewSet
from fournisseurs.views import FournisseurViewSet
from tresorerie.views import (
    CompteTresorerieViewSet,
    MouvementTresorerieViewSet,
    TransfertTresorerieViewSet,
)
from utilisateurs.auth_views import (
    ChangementMotDePasseAPIView,
    ConnexionAPIView,
    DeconnexionAPIView,
    EspacePlateformeAPIView,
    IdentiteAPIView,
    JetonCsrfAPIView,
    SelectionEntrepriseAPIView,
)
from utilisateurs.views import (
    EntreprisePlateformeDetailAPIView,
    EntreprisesPlateformeAPIView,
    MembreEntrepriseDetailAPIView,
    MembrePlateformeDetailAPIView,
    MembresEntrepriseAPIView,
    MembresPlateformeAPIView,
    ProfilUtilisateurAPIView,
    UtilisateurPlateformeDetailAPIView,
    UtilisateursPlateformeAPIView,
)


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

router.register(
    "comptes-tresorerie",
    CompteTresorerieViewSet,
    basename="compte-tresorerie",
)
router.register(
    "mouvements-tresorerie",
    MouvementTresorerieViewSet,
    basename="mouvement-tresorerie",
)
router.register(
    "transferts-tresorerie",
    TransfertTresorerieViewSet,
    basename="transfert-tresorerie",
)


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/csrf/", JetonCsrfAPIView.as_view(), name="auth-csrf"),
    path("api/auth/connexion/", ConnexionAPIView.as_view(), name="auth-connexion"),
    path("api/auth/deconnexion/", DeconnexionAPIView.as_view(), name="auth-deconnexion"),
    path("api/auth/identite/", IdentiteAPIView.as_view(), name="auth-identite"),
    path("api/auth/profil/", ProfilUtilisateurAPIView.as_view(), name="auth-profil"),
    path("api/auth/mot-de-passe/", ChangementMotDePasseAPIView.as_view(), name="auth-mot-de-passe"),
    path("api/auth/entreprise-active/", SelectionEntrepriseAPIView.as_view(), name="auth-entreprise-active"),
    path("api/plateforme/session/", EspacePlateformeAPIView.as_view(), name="plateforme-session"),
    path("api/plateforme/entreprises/", EntreprisesPlateformeAPIView.as_view(), name="plateforme-entreprises"),
    path("api/plateforme/entreprises/<int:pk>/", EntreprisePlateformeDetailAPIView.as_view(), name="plateforme-entreprise-detail"),
    path("api/plateforme/membres/", MembresPlateformeAPIView.as_view(), name="plateforme-membres"),
    path("api/plateforme/membres/<int:pk>/", MembrePlateformeDetailAPIView.as_view(), name="plateforme-membre-detail"),
    path("api/plateforme/utilisateurs/", UtilisateursPlateformeAPIView.as_view(), name="plateforme-utilisateurs"),
    path("api/plateforme/utilisateurs/<int:pk>/", UtilisateurPlateformeDetailAPIView.as_view(), name="plateforme-utilisateur-detail"),
    path("api/entreprise/membres/", MembresEntrepriseAPIView.as_view(), name="entreprise-membres"),
    path("api/entreprise/membres/<int:pk>/", MembreEntrepriseDetailAPIView.as_view(), name="entreprise-membre-detail"),
    path("api/", include(router.urls)),
]
