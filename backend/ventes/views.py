from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework.decorators import action
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from .models import Vente, PaiementVente
from .serializers import VenteSerializer, EncaissementSerializer
from .factures import generer_facture_pdf

from tresorerie.models import CompteTresorerie, MouvementTresorerie


class VenteViewSet(viewsets.ModelViewSet):

    queryset = Vente.objects.select_related(
        "client"
    ).prefetch_related(
        "lignes__article",
        "paiements"
    ).all()

    serializer_class = VenteSerializer

    permission_classes = [AllowAny]

    @action(detail=True, methods=["get"], url_path="facture")
    def facture(self, request, pk=None):
        vente = self.get_object()
        return generer_facture_pdf(vente)

    @action(detail=True, methods=["post"], url_path="paiement")
    @transaction.atomic
    def paiement(self, request, pk=None):

        vente = get_object_or_404(
            Vente.objects.select_for_update(),
            pk=pk
        )

        serializer = EncaissementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        montant = serializer.validated_data["montant"]
        mode_paiement = serializer.validated_data["mode_paiement"]
        observation = serializer.validated_data.get("observation", "")

        if montant > vente.reste_a_payer:
            return Response(
                {
                    "detail": (
                        f"Le montant dépasse le reste à payer "
                        f"({vente.reste_a_payer} FCFA)."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        types_comptes = {
            "ESPECES": "CAISSE",
            "BANQUE": "BANQUE",
            "MOBILE_MONEY": "MOBILE_MONEY",
        }

        type_compte = types_comptes[mode_paiement]

        compte = get_object_or_404(
            CompteTresorerie.objects.select_for_update(),
            type_compte=type_compte,
            actif=True
        )

        paiement = PaiementVente.objects.create(
            vente=vente,
            montant=montant,
            mode_paiement=mode_paiement,
            observation=observation
        )

        MouvementTresorerie.objects.create(
            compte=compte,
            type_mouvement="ENTREE",
            montant=montant,
            libelle=f"Paiement de la vente {vente.numero}",
            paiement_vente=paiement
        )

        compte.solde += montant
        compte.save(update_fields=["solde"])

        vente.montant_paye += montant
        vente.save(update_fields=["montant_paye"])

        return Response(
            VenteSerializer(vente).data,
            status=status.HTTP_200_OK
        )

    http_method_names = [
        "get",
        "post",
        "put",
        "patch",
        "head",
        "options",
    ]