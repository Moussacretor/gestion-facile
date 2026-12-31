from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AppartenanceEntreprise, Entreprise
from .permissions import (
    CLE_SESSION_ENTREPRISE,
    AdministrateurEntrepriseActive,
    EstSuperAdministrateurPlateforme,
    ROLE_ADMINISTRATEUR,
    obtenir_appartenance_active,
)
from .serializers import (
    AppartenanceSerializer,
    CreationEntrepriseSerializer,
    EntrepriseSerializer,
    MembreCreationSerializer,
    ModificationAppartenanceSerializer,
    ProfilUtilisateurSerializer,
    UtilisateurPlateformeSerializer,
)
from .services import (
    creer_entreprise_avec_administrateur,
    creer_membre,
    modifier_appartenance,
    modifier_statut_utilisateur,
)


class ProfilUtilisateurAPIView(APIView):
    """Autorise le propriétaire du compte global à modifier ses champs de profil."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(ProfilUtilisateurSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfilUtilisateurSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class EntreprisesPlateformeAPIView(APIView):
    """Gère le catalogue global des entreprises, réservé au superadministrateur."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [EstSuperAdministrateurPlateforme]

    def get(self, request):
        queryset = Entreprise.objects.all().order_by("nom", "pk")
        return Response(EntrepriseSerializer(queryset, many=True).data)

    def post(self, request):
        serializer = CreationEntrepriseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        donnees = serializer.validated_data.copy()
        administrateur_id = donnees.pop("administrateur_id", None)
        nouvel_administrateur = donnees.pop("nouvel_administrateur", None)
        entreprise, appartenance = creer_entreprise_avec_administrateur(
            donnees_entreprise=donnees,
            administrateur_id=administrateur_id,
            nouvel_administrateur=nouvel_administrateur,
        )
        return Response(
            {
                "entreprise": EntrepriseSerializer(entreprise).data,
                "administrateur": AppartenanceSerializer(appartenance).data,
            },
            status=status.HTTP_201_CREATED,
        )


class EntreprisePlateformeDetailAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [EstSuperAdministrateurPlateforme]

    def _get(self, pk):
        try:
            return Entreprise.objects.get(pk=pk)
        except Entreprise.DoesNotExist as erreur:
            raise NotFound("Entreprise introuvable.") from erreur

    def get(self, request, pk):
        return Response(EntrepriseSerializer(self._get(pk)).data)

    def patch(self, request, pk):
        entreprise = self._get(pk)
        serializer = EntrepriseSerializer(entreprise, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class MembresEntrepriseAPIView(APIView):
    """Expose les membres du seul tenant actif à son administrateur."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [AdministrateurEntrepriseActive]

    def get_queryset(self, request):
        appartenance = obtenir_appartenance_active(request)
        if appartenance is None:
            return AppartenanceEntreprise.objects.none()
        return AppartenanceEntreprise.objects.filter(entreprise_id=appartenance.entreprise_id).select_related("utilisateur", "entreprise")

    def get(self, request):
        return Response(AppartenanceSerializer(self.get_queryset(request).order_by("utilisateur__username"), many=True).data)

    def post(self, request):
        serializer = MembreCreationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        appartenance_active = obtenir_appartenance_active(request)
        membre = creer_membre(entreprise_id=appartenance_active.entreprise_id, donnees=serializer.validated_data)
        return Response(AppartenanceSerializer(membre).data, status=status.HTTP_201_CREATED)


class MembreEntrepriseDetailAPIView(APIView):
    """Modifie une appartenance seulement dans le tenant de la session."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [AdministrateurEntrepriseActive]

    def get(self, request, pk):
        active = obtenir_appartenance_active(request)
        membre = self.get_member(active.entreprise_id, pk)
        return Response(AppartenanceSerializer(membre).data)

    def patch(self, request, pk):
        active = obtenir_appartenance_active(request)
        serializer = ModificationAppartenanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membre = self.get_member(active.entreprise_id, pk)
        if membre.role == ROLE_ADMINISTRATEUR and membre.utilisateur_id != request.user.pk:
            raise PermissionDenied("L'administrateur d'entreprise ne peut pas modifier l'appartenance d'un autre administrateur.")
        if serializer.validated_data.get("role") == ROLE_ADMINISTRATEUR:
            raise PermissionDenied("Seul le superadministrateur plateforme peut désigner un administrateur.")
        membre = modifier_appartenance(
            appartenance_id=pk,
            entreprise_id=active.entreprise_id,
            **serializer.validated_data,
        )
        return Response(AppartenanceSerializer(membre).data)

    @staticmethod
    def get_member(entreprise_id, pk):
        try:
            return AppartenanceEntreprise.objects.select_related("utilisateur").get(pk=pk, entreprise_id=entreprise_id)
        except AppartenanceEntreprise.DoesNotExist as erreur:
            raise NotFound("Membre introuvable.") from erreur


class MembresPlateformeAPIView(APIView):
    """Gère les appartenances globalement sans autoriser leur suppression."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [EstSuperAdministrateurPlateforme]

    def get(self, request):
        queryset = AppartenanceEntreprise.objects.select_related("utilisateur", "entreprise").all()
        entreprise_id = request.query_params.get("entreprise_id")
        if entreprise_id:
            queryset = queryset.filter(entreprise_id=entreprise_id)
        return Response(AppartenanceSerializer(queryset.order_by("entreprise__nom", "utilisateur__username"), many=True).data)

    def post(self, request):
        donnees = request.data.copy()
        entreprise_id = donnees.pop("entreprise_id", None)
        serializer = MembreCreationSerializer(data=donnees)
        serializer.is_valid(raise_exception=True)
        if not entreprise_id:
            raise ValidationError({"entreprise_id": "Ce champ est requis."})
        membre = creer_membre(entreprise_id=entreprise_id, donnees=serializer.validated_data, autoriser_admin=True)
        return Response(AppartenanceSerializer(membre).data, status=status.HTTP_201_CREATED)


class MembrePlateformeDetailAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [EstSuperAdministrateurPlateforme]

    def get(self, request, pk):
        try:
            membre = AppartenanceEntreprise.objects.select_related("utilisateur", "entreprise").get(pk=pk)
        except AppartenanceEntreprise.DoesNotExist as erreur:
            raise NotFound("Appartenance introuvable.") from erreur
        return Response(AppartenanceSerializer(membre).data)

    def patch(self, request, pk):
        serializer = ModificationAppartenanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            membre = AppartenanceEntreprise.objects.get(pk=pk)
        except AppartenanceEntreprise.DoesNotExist as erreur:
            raise NotFound("Appartenance introuvable.") from erreur
        membre = modifier_appartenance(
            appartenance_id=pk,
            entreprise_id=membre.entreprise_id,
            **serializer.validated_data,
        )
        return Response(AppartenanceSerializer(membre).data)


class UtilisateursPlateformeAPIView(APIView):
    """Permet au superadministrateur de rechercher les comptes sans exposer de secrets."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [EstSuperAdministrateurPlateforme]

    def get(self, request):
        User = get_user_model()
        queryset = User.objects.all().order_by("username")
        recherche = request.query_params.get("search", "").strip()
        if recherche:
            queryset = queryset.filter(username__icontains=recherche) | queryset.filter(email__icontains=recherche)
        return Response(UtilisateurPlateformeSerializer(queryset, many=True).data)


class UtilisateurPlateformeDetailAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [EstSuperAdministrateurPlateforme]

    def get(self, request, pk):
        utilisateur = self._get(pk)
        return Response(UtilisateurPlateformeSerializer(utilisateur).data)

    def patch(self, request, pk):
        if set(request.data) != {"is_active"} or not isinstance(request.data.get("is_active"), bool):
            raise ValidationError({"detail": "Seul le champ is_active peut être modifié ici."})
        utilisateur = modifier_statut_utilisateur(utilisateur_id=pk, active=request.data["is_active"])
        return Response(UtilisateurPlateformeSerializer(utilisateur).data)

    @staticmethod
    def _get(pk):
        try:
            return get_user_model().objects.get(pk=pk)
        except get_user_model().DoesNotExist as erreur:
            raise NotFound("Utilisateur introuvable.") from erreur
