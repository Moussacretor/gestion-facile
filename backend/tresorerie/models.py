from decimal import Decimal
from uuid import uuid4

from django.db import models
from django.db.models import Q, Sum
from django.core.validators import MinValueValidator


class CompteTresorerie(models.Model):
    entreprise = models.ForeignKey(
        "utilisateurs.Entreprise",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="comptes_tresorerie",
    )

    TYPES_COMPTE = [
        ("CAISSE", "Caisse"),
        ("BANQUE", "Banque"),
        ("MOBILE_MONEY", "Mobile Money"),
    ]

    nom = models.CharField(max_length=100)
    # L'unicité est portée par la contrainte entreprise/type afin que chaque tenant
    # puisse disposer de ses propres comptes Caisse, Banque et Mobile Money.
    type_compte = models.CharField(max_length=20, choices=TYPES_COMPTE)

    # « solde » reste un cache compatible avec les anciennes écritures ; le solde exposé est recalculé depuis l'ouverture et le journal.
    solde = models.DecimalField(max_digits=15, decimal_places=0, default=0)
    solde_initial = models.DecimalField(max_digits=15, decimal_places=0, default=0)
    date_creation = models.DateTimeField(auto_now_add=True)
    actif = models.BooleanField(default=True)

    @property
    def solde_calcule(self):
        """Calcule le solde depuis le fonds d'ouverture et les opérations du journal."""
        totaux = self.mouvements.aggregate(
            entrees=Sum("montant", filter=Q(type_mouvement="ENTREE")),
            sorties=Sum("montant", filter=Q(type_mouvement="SORTIE")),
        )
        return (
            self.solde_initial
            + (totaux["entrees"] or Decimal("0"))
            - (totaux["sorties"] or Decimal("0"))
        )

    def __str__(self):
        return self.nom

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["entreprise", "type_compte"],
                condition=Q(entreprise__isnull=False),
                name="unique_type_compte_par_entreprise",
            ),
        ]
        verbose_name = "Compte de trésorerie"
        verbose_name_plural = "Comptes de trésorerie"


class MouvementTresorerie(models.Model):
    TYPES_MOUVEMENT = [
        ("ENTREE", "Entrée d'argent"),
        ("SORTIE", "Sortie d'argent"),
    ]
    ORIGINES = [
        ("MANUELLE", "Opération manuelle"),
        ("VENTE", "Paiement de vente"),
        ("ACHAT", "Paiement d'achat"),
        ("TRANSFERT", "Transfert entre comptes"),
        ("ANNULATION", "Annulation d'opération"),
    ]

    compte = models.ForeignKey(
        CompteTresorerie, on_delete=models.PROTECT, related_name="mouvements"
    )
    type_mouvement = models.CharField(max_length=10, choices=TYPES_MOUVEMENT)
    montant = models.DecimalField(
        max_digits=15, decimal_places=0, validators=[MinValueValidator(1)]
    )
    date_mouvement = models.DateTimeField(auto_now_add=True, db_index=True)
    libelle = models.CharField(max_length=255)
    origine = models.CharField(max_length=12, choices=ORIGINES, default="MANUELLE")
    reference = models.CharField(max_length=100, blank=True)
    transfert_id = models.UUIDField(null=True, blank=True, db_index=True)

    # Les relations 1-à-1 rendent impossible la création de deux mouvements pour un même paiement.
    paiement_vente = models.OneToOneField(
        "ventes.PaiementVente",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="mouvement_tresorerie",
    )
    paiement_achat = models.OneToOneField(
        "achats.PaiementAchat",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="mouvement_tresorerie",
    )
    mouvement_origine = models.OneToOneField(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="annulation",
    )

    def __str__(self):
        return f"{self.type_mouvement} - {self.montant} FCFA"

    class Meta:
        ordering = ["-date_mouvement", "-id"]
        verbose_name = "Mouvement de trésorerie"
        verbose_name_plural = "Mouvements de trésorerie"
