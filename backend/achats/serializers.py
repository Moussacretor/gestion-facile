from django.db import transaction
from rest_framework import serializers

from .models import Achat, LigneAchat, PaiementAchat
from articles.models import Article
from stocks.models import MouvementStock
from tresorerie.services import enregistrer_paiement_achat
from utilisateurs.permissions import obtenir_appartenance_active
from utilisateurs.tenancy import (
    filtrer_queryset_entreprise,
    valider_meme_entreprise,
)


class LigneAchatSerializer(serializers.ModelSerializer):

    article_nom = serializers.CharField(
        source="article.nom",
        read_only=True
    )

    sous_total = serializers.ReadOnlyField()

    quantite = serializers.IntegerField(min_value=1)

    prix_unitaire = serializers.DecimalField(
        max_digits=12,
        decimal_places=0,
        min_value=0
    )

    class Meta:
        model = LigneAchat
        fields = [
            "id",
            "article",
            "article_nom",
            "quantite",
            "prix_unitaire",
            "sous_total",
        ]

        read_only_fields = ["sous_total"]


class AchatSerializer(serializers.ModelSerializer):

    lignes = LigneAchatSerializer(many=True)

    fournisseur_nom = serializers.CharField(
        source="fournisseur.nom",
        read_only=True
    )

    reste_a_payer = serializers.ReadOnlyField()
    statut = serializers.ReadOnlyField()

    class Meta:
        model = Achat

        fields = [
            "id",
            "numero",
            "fournisseur",
            "fournisseur_nom",
            "date_achat",
            "lignes",
            "montant_total",
            "montant_paye",
            "reste_a_payer",
            "mode_paiement",
            "statut",
        ]

        read_only_fields = [
            "numero",
            "date_achat",
            "montant_total",
            "reste_a_payer",
            "statut",
        ]

    def validate(self, attrs):
        """Empêche de relier un fournisseur et des articles de tenants différents."""
        fournisseur = attrs.get(
            "fournisseur", self.instance.fournisseur if self.instance else None
        )
        lignes = attrs.get("lignes")
        if lignes is None and self.instance:
            articles = [ligne.article for ligne in self.instance.lignes.select_related("article")]
        else:
            articles = [ligne["article"] for ligne in (lignes or [])]
        valider_meme_entreprise(self.instance, fournisseur, *articles)
        return attrs

    @transaction.atomic
    def create(self, validated_data):

        lignes_data = validated_data.pop("lignes")

        if not lignes_data:
            raise serializers.ValidationError(
                {"lignes": "Un achat doit contenir au moins un article."}
            )

        montant_paye = validated_data.get("montant_paye", 0)
        # L'entreprise sera injectée par le ViewSet sans être choisie par le client API.
        valider_meme_entreprise(
            validated_data.get("entreprise"),
            validated_data.get("fournisseur"),
            *(ligne["article"] for ligne in lignes_data),
        )

        # Vérifier les doublons
        articles_ids = [
            ligne["article"].id for ligne in lignes_data
        ]

        if len(articles_ids) != len(set(articles_ids)):
            raise serializers.ValidationError(
                {"lignes": "Un article ne doit apparaître qu'une seule fois."}
            )

        # Verrouiller les articles pendant l'achat
        articles = Article.objects.select_for_update().filter(
            id__in=articles_ids
        )

        articles_dict = {
            article.id: article for article in articles
        }

        montant_total = 0

        for ligne in lignes_data:

            article = articles_dict.get(ligne["article"].id)

            quantite = ligne["quantite"]
            prix_unitaire = ligne["prix_unitaire"]

            if article is None:
                raise serializers.ValidationError(
                    {"article": "Article introuvable."}
                )

            if not article.actif:
                raise serializers.ValidationError(
                    {"article": f"{article.nom} est désactivé."}
                )

            if article.est_un_service:
                raise serializers.ValidationError(
                    {"article": f"{article.nom} est un service."}
                )

            montant_total += quantite * prix_unitaire

            ligne["article"] = article

        if montant_paye < 0 or montant_paye > montant_total:
            raise serializers.ValidationError(
                {
                    "montant_paye": (
                        "Le montant payé doit être compris entre 0 "
                        "et le montant total."
                    )
                }
            )

        # Créer l'achat
        achat = Achat.objects.create(
            montant_total=montant_total,
            **validated_data
        )
        
        # Enregistrer le paiement initial dans l'historique
        if montant_paye > 0:
            paiement = PaiementAchat.objects.create(
                achat=achat,
                montant=montant_paye,
                mode_paiement=achat.mode_paiement,
                observation="Paiement initial lors de la création de l'achat"
            )

            # Le paiement initial diminue aussi le compte financier correspondant.
            enregistrer_paiement_achat(paiement)

        # Créer les lignes et les entrées de stock
        for ligne in lignes_data:

            LigneAchat.objects.create(
                achat=achat,
                **ligne
            )

            MouvementStock.objects.create(
                article=ligne["article"],
                type_mouvement="ENTREE",
                quantite=ligne["quantite"],
                motif=f"Achat {achat.numero}"
            )

        return achat
    
    
    @transaction.atomic
    def update(self, instance, validated_data):

        lignes_data = validated_data.pop("lignes", None)
        
            # Empêcher la modification directe du montant payé
        montant_paye_envoye = validated_data.get(
            "montant_paye",
            instance.montant_paye
        )

        if montant_paye_envoye != instance.montant_paye:
            raise serializers.ValidationError({
                "montant_paye": (
                    "Le montant payé ne peut pas être modifié directement. "
                    "Veuillez enregistrer un paiement."
                )
            })

        validated_data.pop("montant_paye", None)
            

        # Si les lignes ne sont pas envoyées,
        # on conserve les anciennes lignes.
        if lignes_data is not None:

            if not lignes_data:
                raise serializers.ValidationError({
                    "lignes": "Un achat doit contenir au moins un article."
                })

            # Vérifier les doublons
            articles_ids = [
                ligne["article"].id for ligne in lignes_data
            ]

            if len(articles_ids) != len(set(articles_ids)):
                raise serializers.ValidationError({
                    "lignes": "Un article ne doit apparaître qu'une seule fois."
                })

            # Verrouiller les articles concernés
            anciens_ids = list(
                instance.lignes.values_list("article_id", flat=True)
            )

            tous_ids = set(anciens_ids + articles_ids)

            articles = Article.objects.select_for_update().filter(
                id__in=tous_ids
            )

            articles_dict = {
                article.id: article for article in articles
            }

            # Vérifier les nouveaux articles et calculer le total
            montant_total = 0
            nouvelles_quantites = {}

            for ligne in lignes_data:

                article = articles_dict.get(ligne["article"].id)

                if article is None:
                    raise serializers.ValidationError({
                        "article": "Article introuvable."
                    })

                if not article.actif:
                    raise serializers.ValidationError({
                        "article": f"{article.nom} est désactivé."
                    })

                if article.est_un_service:
                    raise serializers.ValidationError({
                        "article": f"{article.nom} est un service."
                    })

                quantite = ligne["quantite"]
                prix_unitaire = ligne["prix_unitaire"]

                montant_total += quantite * prix_unitaire

                nouvelles_quantites[article.id] = quantite
                ligne["article"] = article

            # Récupérer les anciennes quantités
            anciennes_quantites = {}

            for ligne in instance.lignes.all():
                anciennes_quantites[ligne.article_id] = (
                    anciennes_quantites.get(ligne.article_id, 0)
                    + ligne.quantite
                )

            # Calculer les corrections de stock
            for article_id in tous_ids:

                ancienne = anciennes_quantites.get(article_id, 0)
                nouvelle = nouvelles_quantites.get(article_id, 0)

                difference = nouvelle - ancienne

                article = articles_dict[article_id]

                if difference > 0:

                    MouvementStock.objects.create(
                        article=article,
                        type_mouvement="ENTREE",
                        quantite=difference,
                        motif=f"Modification achat {instance.numero}"
                    )

                elif difference < 0:

                    quantite_sortie = abs(difference)

                    if article.stock_disponible < quantite_sortie:
                        raise serializers.ValidationError({
                            "stock": (
                                f"Impossible de réduire la quantité de "
                                f"{article.nom}. Stock disponible : "
                                f"{article.stock_disponible}."
                            )
                        })

                    MouvementStock.objects.create(
                        article=article,
                        type_mouvement="SORTIE",
                        quantite=quantite_sortie,
                        motif=f"Correction achat {instance.numero}"
                    )

            # Remplacer les anciennes lignes
            instance.lignes.all().delete()

            for ligne in lignes_data:
                LigneAchat.objects.create(
                    achat=instance,
                    **ligne
                )

            instance.montant_total = montant_total
            if instance.montant_paye > instance.montant_total:
                raise serializers.ValidationError({
                    "montant_total": (
                        "Le nouveau montant total ne peut pas être inférieur "
                        "au montant déjà payé."
                    )
                })

        # Vérifier le montant payé
        montant_paye = validated_data.get(
            "montant_paye",
            instance.montant_paye
        )

        if montant_paye < 0 or montant_paye > instance.montant_total:
            raise serializers.ValidationError({
                "montant_paye": (
                    "Le montant payé doit être compris entre 0 "
                    "et le montant total."
                )
            })

        # Mettre à jour les autres informations
        for champ, valeur in validated_data.items():
            setattr(instance, champ, valeur)

        instance.save()

        return instance
    
    
class PaiementAchatSerializer(serializers.ModelSerializer):

    achat = serializers.PrimaryKeyRelatedField(queryset=Achat.objects.none())

    achat_numero = serializers.CharField(
        source="achat.numero",
        read_only=True
    )

    fournisseur_nom = serializers.CharField(
        source="achat.fournisseur.nom",
        read_only=True
    )

    class Meta:
        model = PaiementAchat

        fields = [
            "id",
            "achat",
            "achat_numero",
            "fournisseur_nom",
            "montant",
            "mode_paiement",
            "date_paiement",
            "observation",
        ]

        read_only_fields = [
            "date_paiement",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        appartenance = obtenir_appartenance_active(request) if request else None
        self.fields["achat"].queryset = filtrer_queryset_entreprise(
            Achat.objects.all(),
            appartenance.entreprise_id if appartenance else None,
        )

    def validate_montant(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Le montant du paiement doit être supérieur à zéro."
            )

        return value

    def validate(self, attrs):
        """Refuse un paiement si l'achat n'appartient plus au tenant de session."""
        request = self.context.get("request")
        appartenance = obtenir_appartenance_active(request) if request else None
        if (
            appartenance is None
            or attrs["achat"].entreprise_id != appartenance.entreprise_id
        ):
            raise serializers.ValidationError({
                "achat": "Achat introuvable dans l'entreprise active."
            })
        return attrs

    @transaction.atomic
    def create(self, validated_data):

        request = self.context.get("request")
        appartenance = obtenir_appartenance_active(request) if request else None
        if appartenance is None:
            raise serializers.ValidationError({
                "achat": "Une appartenance active est requise pour payer un achat."
            })

        # Le verrouillage conserve le filtre d'entreprise jusqu'à l'écriture du paiement.
        try:
            achat = filtrer_queryset_entreprise(
                Achat.objects.select_for_update(),
                appartenance.entreprise_id,
            ).get(pk=validated_data["achat"].pk)
        except Achat.DoesNotExist as erreur:
            raise serializers.ValidationError({
                "achat": "Achat introuvable dans l'entreprise active."
            }) from erreur

        montant = validated_data["montant"]

        reste = achat.montant_total - achat.montant_paye

        if montant > reste:
            raise serializers.ValidationError({
                "montant": (
                    f"Le paiement dépasse le reste à payer. "
                    f"Reste disponible : {reste} FCFA."
                )
            })

        paiement = PaiementAchat.objects.create(
            **validated_data
        )

        achat.montant_paye += montant

        achat.save(update_fields=["montant_paye"])

        # Le journal financier et le cumul payé sont enregistrés atomiquement.
        enregistrer_paiement_achat(paiement)

        return paiement
