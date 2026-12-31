from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import AppartenanceEntreprise, Entreprise
from .permissions import ROLE_ADMINISTRATEUR, ROLE_GERANT, ROLE_VENDEUR


class EntrepriseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Entreprise
        fields = ("id", "nom", "active", "devise", "date_creation", "date_modification")
        read_only_fields = ("id", "date_creation", "date_modification")


class ProfilUtilisateurSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ("id", "username", "first_name", "last_name", "email")
        read_only_fields = ("id", "username")

    def validate(self, attrs):
        inconnus = set(getattr(self, "initial_data", {})) - set(self.fields)
        if inconnus:
            raise serializers.ValidationError({champ: "Champ non autorisé." for champ in sorted(inconnus)})
        return attrs


class UtilisateurPlateformeSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ("id", "username", "email", "first_name", "last_name", "is_active", "is_staff", "is_superuser")
        read_only_fields = ("id", "username", "email", "first_name", "last_name", "is_staff", "is_superuser")


class NouvelUtilisateurSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    CHAMPS_AUTORISES = {"username", "email", "first_name", "last_name", "password"}

    def validate_username(self, username):
        if get_user_model().objects.filter(username=username).exists():
            raise serializers.ValidationError("Ce nom d'utilisateur existe déjà.")
        return username

    def validate(self, attrs):
        inconnus = set(getattr(self, "initial_data", {})) - set(self.fields)
        if inconnus:
            raise serializers.ValidationError({champ: "Champ non autorisé." for champ in sorted(inconnus)})
        return attrs


class CreationEntrepriseSerializer(serializers.Serializer):
    nom = serializers.CharField(max_length=180)
    active = serializers.BooleanField(default=True)
    devise = serializers.ChoiceField(choices=("XOF",), default="XOF")
    administrateur_id = serializers.IntegerField(required=False)
    nouvel_administrateur = NouvelUtilisateurSerializer(required=False)

    def validate(self, attrs):
        inconnus = set(getattr(self, "initial_data", {})) - set(self.fields)
        compte = getattr(self, "initial_data", {}).get("nouvel_administrateur") or {}
        inconnus_compte = set(compte) - NouvelUtilisateurSerializer.CHAMPS_AUTORISES
        if inconnus:
            raise serializers.ValidationError({champ: "Champ non autorisé." for champ in sorted(inconnus)})
        if inconnus_compte:
            raise serializers.ValidationError({"nouvel_administrateur": "Le compte contient des champs non autorisés."})
        return attrs


class MembreCreationSerializer(serializers.Serializer):
    utilisateur_id = serializers.IntegerField(required=False)
    nouvel_utilisateur = NouvelUtilisateurSerializer(required=False)
    role = serializers.ChoiceField(choices=(ROLE_ADMINISTRATEUR, ROLE_GERANT, ROLE_VENDEUR))

    def validate(self, attrs):
        inconnus = set(getattr(self, "initial_data", {})) - set(self.fields)
        compte = getattr(self, "initial_data", {}).get("nouvel_utilisateur") or {}
        inconnus_compte = set(compte) - NouvelUtilisateurSerializer.CHAMPS_AUTORISES
        if inconnus:
            raise serializers.ValidationError({champ: "Champ non autorisé." for champ in sorted(inconnus)})
        if inconnus_compte:
            raise serializers.ValidationError({"nouvel_utilisateur": "Le compte contient des champs non autorisés."})
        return attrs


class AppartenanceSerializer(serializers.ModelSerializer):
    utilisateur_id = serializers.IntegerField(source="utilisateur.id", read_only=True)
    username = serializers.CharField(source="utilisateur.username", read_only=True)
    email = serializers.EmailField(source="utilisateur.email", read_only=True)

    class Meta:
        model = AppartenanceEntreprise
        fields = ("id", "utilisateur_id", "username", "email", "entreprise", "role", "active", "date_creation", "date_modification")
        read_only_fields = fields


class ModificationAppartenanceSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=(ROLE_ADMINISTRATEUR, ROLE_GERANT, ROLE_VENDEUR), required=False)
    active = serializers.BooleanField(required=False)

    def validate(self, attrs):
        inconnus = set(getattr(self, "initial_data", {})) - set(self.fields)
        if inconnus:
            raise serializers.ValidationError({champ: "Champ non autorisé." for champ in sorted(inconnus)})
        if not attrs:
            raise serializers.ValidationError("Indiquez au moins un champ à modifier.")
        return attrs
