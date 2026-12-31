from articles.models import Article

from django.db import models
from fournisseurs.models import Fournisseur
from django.db.models import Q
from utilisateurs.models import Entreprise


class Achat(models.Model):

    entreprise = models.ForeignKey(
        Entreprise,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="achats",
    )

    MODES_PAIEMENT = [
        ('ESPECES', 'Espèces'),
        ('BANQUE', 'Banque'),
        ('MOBILE_MONEY', 'Mobile Money'),
    ]

    numero = models.CharField(
        max_length=30,
        unique=True,
        blank=True
    )

    fournisseur = models.ForeignKey(
        Fournisseur,
        on_delete=models.PROTECT,
        related_name='achats'
    )

    date_achat = models.DateTimeField(auto_now_add=True)

    montant_total = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        default=0
    )

    montant_paye = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        default=0
    )

    mode_paiement = models.CharField(
        max_length=20,
        choices=MODES_PAIEMENT,
        default='ESPECES'
    )

    @property
    def reste_a_payer(self):
        return self.montant_total - self.montant_paye

    @property
    def statut(self):
        if self.montant_paye == 0:
            return "IMPAYEE"
        elif self.montant_paye < self.montant_total:
            return "PARTIELLEMENT_PAYEE"
        return "PAYEE"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if not self.numero:
            self.numero = f"ACH-{self.pk:06d}"
            super().save(update_fields=['numero'])

    def __str__(self):
        return self.numero or "Nouvel achat"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["entreprise", "numero"],
                condition=Q(entreprise__isnull=False),
                name="unique_numero_achat_par_entreprise",
            ),
        ]
        ordering = ['-date_achat']
        verbose_name = "Achat"
        verbose_name_plural = "Achats"
        
        

class LigneAchat(models.Model):

    achat = models.ForeignKey(
        Achat,
        on_delete=models.CASCADE,
        related_name='lignes'
    )

    article = models.ForeignKey(
        Article,
        on_delete=models.PROTECT,
        related_name='lignes_achat'
    )

    quantite = models.PositiveIntegerField()

    prix_unitaire = models.DecimalField(
        max_digits=12,
        decimal_places=0
    )

    @property
    def sous_total(self):
        return self.quantite * self.prix_unitaire

    def __str__(self):
        return f"{self.article.nom} - {self.quantite}"

    class Meta:
        verbose_name = "Ligne d'achat"
        verbose_name_plural = "Lignes d'achat"


class PaiementAchat(models.Model):

    MODES_PAIEMENT = [
        ('ESPECES', 'Espèces'),
        ('BANQUE', 'Banque'),
        ('MOBILE_MONEY', 'Mobile Money'),
    ]

    achat = models.ForeignKey(
        Achat,
        on_delete=models.PROTECT,
        related_name='paiements'
    )

    montant = models.DecimalField(
        max_digits=12,
        decimal_places=0
    )

    mode_paiement = models.CharField(
        max_length=20,
        choices=MODES_PAIEMENT,
        default='ESPECES'
    )

    date_paiement = models.DateTimeField(
        auto_now_add=True
    )

    observation = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.achat.numero} - {self.montant} FCFA"

    class Meta:
        ordering = ['-date_paiement']
        verbose_name = "Paiement d'achat"
        verbose_name_plural = "Paiements des achats"
