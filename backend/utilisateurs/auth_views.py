import hashlib

from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from .models import AppartenanceEntreprise
from .permissions import CLE_SESSION_ENTREPRISE, EstSuperAdministrateurPlateforme


def _appartenances_actives(utilisateur):
    """Expose uniquement les appartenances actives à des entreprises actives."""
    appartenances = (
        AppartenanceEntreprise.objects.select_related("entreprise")
        .filter(utilisateur=utilisateur, active=True, entreprise__active=True)
        .order_by("entreprise__nom", "entreprise_id")
    )
    return [
        {
            "entreprise_id": appartenance.entreprise_id,
            "entreprise_nom": appartenance.entreprise.nom,
            "role": appartenance.role,
        }
        for appartenance in appartenances
    ]


def _identite_publique(utilisateur, entreprise_active_id=None):
    """Construit une réponse d'identité sans donnée de mot de passe ni de session."""
    appartenances = _appartenances_actives(utilisateur)
    entreprise_active = next(
        (
            appartenance
            for appartenance in appartenances
            if appartenance["entreprise_id"] == entreprise_active_id
        ),
        None,
    )
    return {
        "id": utilisateur.pk,
        "username": utilisateur.get_username(),
        "first_name": utilisateur.first_name,
        "last_name": utilisateur.last_name,
        "superadministrateur_plateforme": bool(utilisateur.is_superuser),
        "appartenances": appartenances,
        "entreprise_active": entreprise_active,
    }


class ConnexionRateThrottle(SimpleRateThrottle):
    """Limite les essais par adresse IP et identifiant sans journaliser le secret."""

    scope = "connexion"

    def get_cache_key(self, request, view):
        adresse = self.get_ident(request)
        nom = str(request.data.get("username", "")).strip().casefold()
        empreinte = hashlib.sha256(nom.encode("utf-8")).hexdigest()[:16]
        return self.cache_format % {"scope": self.scope, "ident": f"{adresse}:{empreinte}"}


class JetonCsrfAPIView(APIView):
    """Initialise le cookie CSRF HttpOnly et remet le jeton à garder en mémoire."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"csrf_token": get_token(request)})


@method_decorator(csrf_protect, name="dispatch")
class ConnexionAPIView(APIView):
    """Authentifie un compte actif et ouvre une session Django protégée."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ConnexionRateThrottle]

    def post(self, request):
        nom = request.data.get("username")
        mot_de_passe = request.data.get("password")
        if not isinstance(nom, str) or not nom.strip() or not isinstance(mot_de_passe, str) or not mot_de_passe:
            raise ValidationError({"detail": "Identifiant et mot de passe requis."})

        utilisateur = authenticate(request, username=nom.strip(), password=mot_de_passe)
        if utilisateur is None or not utilisateur.is_active:
            # Même réponse pour un compte absent, un mot de passe faux ou un compte désactivé.
            return Response(
                {"detail": "Identifiant ou mot de passe incorrect."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        login(request, utilisateur)
        request.session.pop(CLE_SESSION_ENTREPRISE, None)
        return Response(_identite_publique(utilisateur))


class DeconnexionAPIView(APIView):
    """Ferme la session côté serveur après validation CSRF de SessionAuthentication."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class IdentiteAPIView(APIView):
    """Retourne le profil courant et les entreprises accessibles par appartenance."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        entreprise_id = request.session.get(CLE_SESSION_ENTREPRISE)
        if entreprise_id and not any(
            item["entreprise_id"] == entreprise_id
            for item in _appartenances_actives(request.user)
        ):
            # Une entreprise désactivée ou une appartenance révoquée invalide le contexte.
            request.session.pop(CLE_SESSION_ENTREPRISE, None)
            entreprise_id = None
        return Response(_identite_publique(request.user, entreprise_id))


class ChangementMotDePasseAPIView(APIView):
    """Change le mot de passe après vérification de l'ancien et des règles Django."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ancien = request.data.get("ancien_mot_de_passe")
        nouveau = request.data.get("nouveau_mot_de_passe")
        if not isinstance(ancien, str) or not isinstance(nouveau, str):
            raise ValidationError({"detail": "Les deux mots de passe sont requis."})
        if not request.user.check_password(ancien):
            raise ValidationError({"ancien_mot_de_passe": "Le mot de passe actuel est incorrect."})

        try:
            validate_password(nouveau, user=request.user)
        except DjangoValidationError as erreur:
            raise ValidationError({"nouveau_mot_de_passe": list(erreur.messages)}) from erreur

        request.user.set_password(nouveau)
        request.user.save(update_fields=["password"])
        update_session_auth_hash(request, request.user)
        return Response({"detail": "Mot de passe modifié."})


class SelectionEntrepriseAPIView(APIView):
    """Sélectionne un tenant seulement après vérification d'une appartenance active."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        entreprise_id = request.data.get("entreprise_id")
        try:
            entreprise_id = int(entreprise_id)
        except (TypeError, ValueError):
            raise ValidationError({"entreprise_id": "Identifiant d'entreprise invalide."})

        appartenance = AppartenanceEntreprise.objects.filter(
            utilisateur=request.user,
            entreprise_id=entreprise_id,
            active=True,
            entreprise__active=True,
        ).first()
        if appartenance is None:
            raise PermissionDenied("Aucune appartenance active ne donne accès à cette entreprise.")

        request.session[CLE_SESSION_ENTREPRISE] = appartenance.entreprise_id
        request.session.modified = True
        return Response(_identite_publique(request.user, appartenance.entreprise_id))


class EspacePlateformeAPIView(APIView):
    """Sépare l'accès plateforme du contexte d'entreprise commerciale."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [EstSuperAdministrateurPlateforme]

    def get(self, request):
        return Response({"espace": "plateforme", "utilisateur": request.user.get_username()})
