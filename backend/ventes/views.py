from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework.decorators import action
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework import status

from .models import Vente, PaiementVente
from .serializers import VenteSerializer, EncaissementSerializer
from .factures import generer_facture_pdf

from tresorerie.services import enregistrer_paiement_vente
from utilisateurs.permissions import PermissionEntreprise, obtenir_appartenance_active
from utilisateurs.tenancy import filtrer_queryset_entreprise
from utilisateurs.models import AppartenanceEntreprise


class VenteViewSet(viewsets.ModelViewSet):

    queryset = Vente.objects.select_related(
        "client"
    ).prefetch_related(
        "lignes__article",
        "paiements"
    ).all()

    serializer_class = VenteSerializer

    permission_classes = [PermissionEntreprise]

    def get_queryset(self):
        """Limite les ventes consultables à l'entreprise active de la session."""
        appartenance = obtenir_appartenance_active(self.request)
        return filtrer_queryset_entreprise(
            self._filtrer_ventes_par_createur(
                super().get_queryset(), appartenance
            ),
            appartenance.entreprise_id if appartenance else None,
        )

    def _filtrer_ventes_par_createur(self, queryset, appartenance):
        """Les vendeurs ne voient que leurs ventes; les responsables voient le tenant."""
        if appartenance and appartenance.role == AppartenanceEntreprise.VENDEUR:
            return queryset.filter(cree_par=self.request.user)
        return queryset

    def perform_create(self, serializer):
        # La relation tenant est imposée par le serveur, pas par l'identifiant reçu.
        appartenance = obtenir_appartenance_active(self.request)
        serializer.save(
            entreprise=appartenance.entreprise,
            cree_par=self.request.user,
        )

    @action(detail=True, methods=["get"], url_path="facture")
    def facture(self, request, pk=None):
        vente = self.get_object()
        return generer_facture_pdf(vente)

    @action(detail=True, methods=["post"], url_path="paiement")
    @transaction.atomic
    def paiement(self, request, pk=None):

        # Résout d'abord l'objet via le queryset tenanté et le contrôle vendeur.
        vente = self.get_object()
        appartenance = obtenir_appartenance_active(request)
        vente = get_object_or_404(
            self.get_queryset().select_for_update(),
            pk=vente.pk,
            entreprise_id=appartenance.entreprise_id,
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

        paiement = PaiementVente.objects.create(
            vente=vente,
            montant=montant,
            mode_paiement=mode_paiement,
            observation=observation
        )

        # Un paiement et son mouvement sont enregistrés dans la même transaction.
        enregistrer_paiement_vente(
            paiement,
            entreprise_id=appartenance.entreprise_id,
        )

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
