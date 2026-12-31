from uuid import uuid4

from django.db import transaction
from rest_framework.exceptions import ValidationError

from .models import CompteTresorerie, MouvementTresorerie
from utilisateurs.tenancy import valider_meme_entreprise


COMPTES_PAR_MODE = {
    "ESPECES": "CAISSE",
    "BANQUE": "BANQUE",
    "MOBILE_MONEY": "MOBILE_MONEY",
}


def obtenir_compte_paiement(mode_paiement, entreprise_id=None):
    """Verrouille le compte actif du mode et, si fourni, du tenant demandé."""
    type_compte = COMPTES_PAR_MODE.get(mode_paiement)
    if type_compte is None:
        raise ValidationError({"mode_paiement": "Mode de paiement inconnu."})

    try:
        comptes = CompteTresorerie.objects.select_for_update().filter(
            type_compte=type_compte,
            actif=True,
        )
        if entreprise_id is not None:
            comptes = comptes.filter(entreprise_id=entreprise_id)
        return comptes.get()
    except CompteTresorerie.DoesNotExist as erreur:
        raise ValidationError({
            "mode_paiement": f"Aucun compte actif de type {type_compte} n’est configuré."
        }) from erreur


def synchroniser_solde_cache(compte):
    """Actualise le champ historique solde depuis le fonds d'ouverture et le journal."""
    compte.solde = compte.solde_calcule
    compte.save(update_fields=["solde"])


@transaction.atomic
def enregistrer_paiement_vente(paiement, entreprise_id=None):
    """Ajoute une seule entrée de trésorerie pour un paiement de vente."""
    from ventes.models import PaiementVente

    paiement = PaiementVente.objects.select_for_update().select_related(
        "vente"
    ).get(pk=paiement.pk)
    entreprise_vente_id = paiement.vente.entreprise_id
    tenant_attendu_id = entreprise_id or entreprise_vente_id
    if tenant_attendu_id is None or entreprise_vente_id != tenant_attendu_id:
        raise ValidationError({
            "vente": "La vente ne relève pas de l'entreprise active."
        })

    existant = MouvementTresorerie.objects.filter(paiement_vente=paiement).first()
    if existant:
        if existant.compte.entreprise_id != tenant_attendu_id:
            raise ValidationError({
                "compte": "Le mouvement existant est rattaché à une autre entreprise."
            })
        return existant

    compte = obtenir_compte_paiement(
        paiement.mode_paiement,
        entreprise_id=tenant_attendu_id,
    )
    valider_meme_entreprise(paiement.vente, compte)
    mouvement = MouvementTresorerie.objects.create(
        compte=compte,
        type_mouvement="ENTREE",
        montant=paiement.montant,
        libelle=f"Paiement de la vente {paiement.vente.numero}",
        origine="VENTE",
        reference=paiement.vente.numero,
        paiement_vente=paiement,
    )
    synchroniser_solde_cache(compte)
    return mouvement


@transaction.atomic
def enregistrer_paiement_achat(paiement):
    """Ajoute une seule sortie de trésorerie pour un paiement fournisseur."""
    from achats.models import PaiementAchat

    paiement = PaiementAchat.objects.select_for_update().select_related(
        "achat", "achat__fournisseur"
    ).prefetch_related("achat__lignes__article").get(pk=paiement.pk)
    entreprise_achat_id = paiement.achat.entreprise_id
    if entreprise_achat_id is None:
        raise ValidationError({
            "achat": "Un achat doit appartenir à une entreprise pour être payé."
        })
    if paiement.achat.fournisseur.entreprise_id != entreprise_achat_id:
        raise ValidationError({
            "achat": "Le fournisseur de l'achat appartient à une autre entreprise."
        })
    if any(
        ligne.achat_id != paiement.achat_id
        or ligne.article.entreprise_id != entreprise_achat_id
        for ligne in paiement.achat.lignes.all()
    ):
        raise ValidationError({
            "achat": "Une ligne de l'achat référence un article d'une autre entreprise."
        })

    existant = MouvementTresorerie.objects.select_related("compte").filter(
        paiement_achat=paiement
    ).first()
    if existant:
        if existant.compte.entreprise_id != entreprise_achat_id:
            raise ValidationError({
                "compte": "Le mouvement existant est rattaché à une autre entreprise."
            })
        return existant

    compte = obtenir_compte_paiement(
        paiement.mode_paiement,
        entreprise_id=entreprise_achat_id,
    )
    valider_meme_entreprise(paiement.achat, compte)
    if compte.solde_calcule < paiement.montant:
        raise ValidationError({
            "montant": (
                f"Solde insuffisant sur {compte.nom}. "
                f"Solde disponible : {compte.solde_calcule} FCFA."
            )
        })

    mouvement = MouvementTresorerie.objects.create(
        compte=compte,
        type_mouvement="SORTIE",
        montant=paiement.montant,
        libelle=f"Paiement de l’achat {paiement.achat.numero}",
        origine="ACHAT",
        reference=paiement.achat.numero,
        paiement_achat=paiement,
    )
    synchroniser_solde_cache(compte)
    return mouvement


@transaction.atomic
def enregistrer_operation(
    compte_id, type_mouvement, montant, libelle, entreprise_id, reference=""
):
    """Crée une entrée ou sortie manuelle et met à jour le solde dans la même transaction."""
    if entreprise_id is None:
        raise ValidationError({"compte": "Une entreprise active est requise."})
    try:
        compte = CompteTresorerie.objects.select_for_update().get(
            pk=compte_id,
            entreprise_id=entreprise_id,
        )
    except CompteTresorerie.DoesNotExist as erreur:
        raise ValidationError({
            "compte": "Compte introuvable dans l'entreprise active."
        }) from erreur
    if not compte.actif:
        raise ValidationError({"compte": "Ce compte est inactif."})
    if type_mouvement == "SORTIE" and compte.solde_calcule < montant:
        raise ValidationError({
            "montant": f"Solde insuffisant sur {compte.nom} ({compte.solde_calcule} FCFA disponibles)."
        })

    mouvement = MouvementTresorerie.objects.create(
        compte=compte,
        type_mouvement=type_mouvement,
        montant=montant,
        libelle=libelle,
        origine="MANUELLE",
        reference=reference or f"TRES-{uuid4().hex[:12].upper()}",
    )
    synchroniser_solde_cache(compte)
    return mouvement


@transaction.atomic
def effectuer_transfert(
    compte_source_id,
    compte_destination_id,
    montant,
    libelle,
    entreprise_id,
    reference="",
):
    """Écrit les deux jambes d’un transfert après verrouillage ordonné des comptes."""
    if entreprise_id is None:
        raise ValidationError({
            "detail": "Une entreprise active est requise pour effectuer un transfert."
        })
    if compte_source_id == compte_destination_id:
        raise ValidationError({"compte_destination": "Choisissez deux comptes différents."})

    comptes = {
        compte.pk: compte
        for compte in CompteTresorerie.objects.select_for_update()
        .filter(
            pk__in=[compte_source_id, compte_destination_id],
            entreprise_id=entreprise_id,
        )
        .order_by("pk")
    }
    source = comptes.get(compte_source_id)
    destination = comptes.get(compte_destination_id)
    if source is None or destination is None:
        raise ValidationError("Un des comptes sélectionnés est introuvable.")
    if not source.actif or not destination.actif:
        raise ValidationError("Les deux comptes du transfert doivent être actifs.")
    if source.entreprise_id != entreprise_id or destination.entreprise_id != entreprise_id:
        raise ValidationError({
            "detail": "Les comptes doivent appartenir à l'entreprise active."
        })
    valider_meme_entreprise(source, destination)
    if source.solde_calcule < montant:
        raise ValidationError({
            "montant": f"Solde insuffisant sur {source.nom} ({source.solde_calcule} FCFA disponibles)."
        })

    transfert_id = uuid4()
    reference_operation = reference or f"TRF-{transfert_id.hex[:12].upper()}"
    sortie = MouvementTresorerie.objects.create(
        compte=source,
        type_mouvement="SORTIE",
        montant=montant,
        libelle=libelle,
        origine="TRANSFERT",
        reference=reference_operation,
        transfert_id=transfert_id,
    )
    MouvementTresorerie.objects.create(
        compte=destination,
        type_mouvement="ENTREE",
        montant=montant,
        libelle=libelle,
        origine="TRANSFERT",
        reference=reference_operation,
        transfert_id=transfert_id,
    )
    synchroniser_solde_cache(source)
    synchroniser_solde_cache(destination)
    return sortie


@transaction.atomic
def annuler_operation(mouvement_id, entreprise_id):
    """Annule une opération manuelle ou un transfert par des écritures inverses traçables."""
    if entreprise_id is None:
        raise ValidationError({"detail": "Une entreprise active est requise."})
    try:
        mouvement = MouvementTresorerie.objects.select_for_update().select_related(
            "compte"
        ).get(pk=mouvement_id, compte__entreprise_id=entreprise_id)
    except MouvementTresorerie.DoesNotExist as erreur:
        raise ValidationError({
            "detail": "Opération introuvable dans l'entreprise active."
        }) from erreur
    mouvement_pk = mouvement.pk
    if mouvement.origine in {"VENTE", "ACHAT", "ANNULATION"}:
        raise ValidationError(
            "Cette opération ne peut pas être annulée ici. Corrigez le paiement depuis sa vente ou son achat."
        )

    originaux = [mouvement]
    if mouvement.origine == "TRANSFERT":
        # Les deux jambes sont verrouillées dans l’ordre des comptes pour éviter les interblocages.
        originaux = list(
            MouvementTresorerie.objects.select_for_update()
            .filter(
                transfert_id=mouvement.transfert_id,
                compte__entreprise_id=entreprise_id,
            )
            .order_by("compte_id", "pk")
        )
        if len(originaux) != 2:
            raise ValidationError("Le transfert est incomplet et ne peut pas être annulé.")
        mouvement = next(original for original in originaux if original.pk == mouvement_pk)
    else:
        mouvement = MouvementTresorerie.objects.select_for_update().get(
            pk=mouvement_pk,
            compte__entreprise_id=entreprise_id,
        )

    if any(MouvementTresorerie.objects.filter(mouvement_origine=original).exists() for original in originaux):
        raise ValidationError("Cette opération a déjà été annulée.")

    comptes = {
        compte.pk: compte
        for compte in CompteTresorerie.objects.select_for_update()
        .filter(
            pk__in=[original.compte_id for original in originaux],
            entreprise_id=entreprise_id,
        )
        .order_by("pk")
    }
    if len(comptes) != len({original.compte_id for original in originaux}):
        raise ValidationError("Le mouvement référence un compte hors de l'entreprise active.")
    for original in originaux:
        compte = comptes[original.compte_id]
        if original.type_mouvement == "ENTREE" and compte.solde_calcule < original.montant:
            raise ValidationError({
                "detail": f"Solde insuffisant sur {compte.nom} pour annuler cette entrée."
            })

    transfert_inverse = uuid4() if len(originaux) == 2 else None
    annulations = []
    for original in originaux:
        inverse = "SORTIE" if original.type_mouvement == "ENTREE" else "ENTREE"
        reference_origine = original.reference or f"opération {original.pk}"
        annulations.append(MouvementTresorerie.objects.create(
            compte=comptes[original.compte_id],
            type_mouvement=inverse,
            montant=original.montant,
            libelle=f"Annulation de {reference_origine}",
            origine="ANNULATION",
            reference=f"ANN-{original.reference or original.pk}",
            transfert_id=transfert_inverse,
            mouvement_origine=original,
        ))
    for compte in comptes.values():
        synchroniser_solde_cache(compte)
    return annulations[0]
