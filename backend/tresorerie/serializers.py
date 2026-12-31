from rest_framework import serializers

from .models import CompteTresorerie, MouvementTresorerie
from .services import annuler_operation, effectuer_transfert, enregistrer_operation
from utilisateurs.permissions import obtenir_appartenance_active
from utilisateurs.tenancy import filtrer_queryset_entreprise, valider_meme_entreprise


class CompteTresorerieSerializer(serializers.ModelSerializer):
    solde = serializers.DecimalField(max_digits=15, decimal_places=0, read_only=True, source="solde_calcule")

    class Meta:
        model = CompteTresorerie
        fields = ["id", "nom", "type_compte", "solde", "date_creation", "actif"]
        read_only_fields = ["id", "solde", "date_creation"]

    def validate(self, attrs):
        # La base impose l'unicité par entreprise ; on la valide ici pour retourner
        # une erreur API lisible plutôt qu'une exception d'intégrité non gérée.
        appartenance = obtenir_appartenance_active(self.context.get("request"))
        entreprise_id = (
            self.instance.entreprise_id
            if self.instance is not None
            else appartenance.entreprise_id if appartenance else None
        )
        if entreprise_id is None:
            raise serializers.ValidationError({
                "type_compte": "Une entreprise active est requise pour ce compte."
            })

        type_compte = attrs.get(
            "type_compte",
            self.instance.type_compte if self.instance is not None else None,
        )
        comptes_du_type = CompteTresorerie.objects.filter(
            entreprise_id=entreprise_id,
            type_compte=type_compte,
        )
        if self.instance is not None:
            comptes_du_type = comptes_du_type.exclude(pk=self.instance.pk)
        if comptes_du_type.exists():
            raise serializers.ValidationError({
                "type_compte": "Un compte de ce type existe déjà dans l'entreprise active."
            })
        return attrs


class MouvementTresorerieSerializer(serializers.ModelSerializer):
    compte_nom = serializers.CharField(source="compte.nom", read_only=True)
    type_mouvement_libelle = serializers.CharField(source="get_type_mouvement_display", read_only=True)
    origine_libelle = serializers.CharField(source="get_origine_display", read_only=True)
    motif = serializers.CharField(source="libelle", max_length=255)

    class Meta:
        model = MouvementTresorerie
        fields = [
            "id", "compte", "compte_nom", "type_mouvement", "type_mouvement_libelle",
            "origine", "origine_libelle", "montant", "date_mouvement", "motif",
            "reference", "transfert_id", "paiement_vente", "paiement_achat", "mouvement_origine",
        ]
        read_only_fields = [
            "id", "compte_nom", "type_mouvement_libelle", "origine", "origine_libelle",
            "date_mouvement", "transfert_id", "paiement_vente", "paiement_achat", "mouvement_origine",
        ]

    def create(self, validated_data):
        # Le service verrouille le compte, contrôle le solde et écrit le journal en transaction.
        appartenance = obtenir_appartenance_active(self.context.get("request"))
        if appartenance is None:
            raise serializers.ValidationError({
                "compte": "Une appartenance active est requise pour créer un mouvement."
            })
        return enregistrer_operation(
            compte_id=validated_data["compte"].pk,
            type_mouvement=validated_data["type_mouvement"],
            montant=validated_data["montant"],
            libelle=validated_data["libelle"],
            reference=validated_data.get("reference", ""),
            entreprise_id=appartenance.entreprise_id,
        )


class TransfertTresorerieSerializer(serializers.Serializer):
    compte_source = serializers.PrimaryKeyRelatedField(queryset=CompteTresorerie.objects.none())
    compte_destination = serializers.PrimaryKeyRelatedField(queryset=CompteTresorerie.objects.none())
    montant = serializers.DecimalField(max_digits=15, decimal_places=0, min_value=1)
    motif = serializers.CharField(max_length=255)
    reference = serializers.CharField(max_length=100, required=False, allow_blank=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        appartenance = obtenir_appartenance_active(self.context.get("request"))
        comptes = filtrer_queryset_entreprise(
            CompteTresorerie.objects.all(),
            appartenance.entreprise_id if appartenance else None,
        )
        self.fields["compte_source"].queryset = comptes
        self.fields["compte_destination"].queryset = comptes

    def validate(self, attrs):
        appartenance = obtenir_appartenance_active(self.context.get("request"))
        if appartenance is None:
            raise serializers.ValidationError(
                "Une appartenance active est requise pour effectuer un transfert."
            )
        if attrs["compte_source"].pk == attrs["compte_destination"].pk:
            raise serializers.ValidationError({"compte_destination": "Choisissez deux comptes différents."})
        if any(
            compte.entreprise_id != appartenance.entreprise_id
            for compte in (attrs["compte_source"], attrs["compte_destination"])
        ):
            raise serializers.ValidationError(
                "Les deux comptes doivent appartenir à l'entreprise active."
            )
        valider_meme_entreprise(attrs["compte_source"], attrs["compte_destination"])
        return attrs

    def create(self, validated_data):
        # Les deux écritures opposées sont créées atomiquement par le service.
        return effectuer_transfert(
            compte_source_id=validated_data["compte_source"].pk,
            compte_destination_id=validated_data["compte_destination"].pk,
            montant=validated_data["montant"],
            libelle=validated_data["motif"],
            reference=validated_data.get("reference", ""),
            entreprise_id=obtenir_appartenance_active(
                self.context["request"]
            ).entreprise_id,
        )


class AnnulationTresorerieSerializer(serializers.Serializer):
    def save(self, **kwargs):
        # Une annulation ajoute une écriture inverse et conserve l’opération d’origine.
        appartenance = obtenir_appartenance_active(self.context.get("request"))
        if appartenance is None:
            raise serializers.ValidationError(
                "Une appartenance active est requise pour annuler une opération."
            )
        return annuler_operation(
            self.context["mouvement_id"],
            entreprise_id=appartenance.entreprise_id,
        )
