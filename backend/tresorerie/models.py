from django.db import models
from django.core.validators import MinValueValidator


class CompteTresorerie(models.Model):

    TYPES_COMPTE = [
        ("CAISSE", "Caisse"),
        ("BANQUE", "Banque"),
        ("MOBILE_MONEY", "Mobile Money"),
    ]

    nom = models.CharField(max_length=100)

    type_compte = models.CharField(
        max_length=20,
        choices=TYPES_COMPTE,
        unique=True
    )

    solde = models.DecimalField(
        max_digits=15,
        decimal_places=0,
        default=0
    )

    actif = models.BooleanField(default=True)

    def __str__(self):
        return self.nom

    class Meta:
        verbose_name = "Compte de trésorerie"
        verbose_name_plural = "Comptes de trésorerie"
        
class MouvementTresorerie(models.Model):

    TYPES_MOUVEMENT = [
        ("ENTREE", "Entrée d'argent"),
        ("SORTIE", "Sortie d'argent"),
    ]

    compte = models.ForeignKey(
        CompteTresorerie,
        on_delete=models.PROTECT,
        related_name="mouvements"
    )

    type_mouvement = models.CharField(
        max_length=10,
        choices=TYPES_MOUVEMENT
    )

    montant = models.DecimalField(
        max_digits=15,
        decimal_places=0,
        validators=[MinValueValidator(1)]
    )

    date_mouvement = models.DateTimeField(
        auto_now_add=True
    )

    libelle = models.CharField(
        max_length=255
    )

    paiement_vente = models.OneToOneField(
        "ventes.PaiementVente",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="mouvement_tresorerie"
    )

    def __str__(self):
        return f"{self.type_mouvement} - {self.montant} FCFA"

    class Meta:
        ordering = ["-date_mouvement"]
        verbose_name = "Mouvement de trésorerie"
        verbose_name_plural = "Mouvements de trésorerie"