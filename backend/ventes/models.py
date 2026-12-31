from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from clients.models import Client
from articles.models import Article
from django.core.validators import MinValueValidator
from django.db.models import Q
from utilisateurs.models import Entreprise



class Vente(models.Model):

    entreprise = models.ForeignKey(
        Entreprise,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ventes",
    )

    # NULL est réservé aux ventes historiques dont le créateur est inconnu.
    # Les nouvelles ventes passent par l'API et doivent toujours avoir un auteur.
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ventes_creees",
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

    client = models.ForeignKey(
        Client,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ventes'
    )

    date_vente = models.DateTimeField(auto_now_add=True)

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
        if self._state.adding and self.cree_par_id is None:
            raise ValidationError({
                "cree_par": "Le créateur est obligatoire pour une nouvelle vente."
            })

        if not self._state.adding:
            createur_initial = type(self).objects.filter(pk=self.pk).values_list(
                "cree_par_id", flat=True
            ).first()
            if createur_initial is not None and createur_initial != self.cree_par_id:
                raise ValidationError({
                    "cree_par": "Le créateur d'une vente existante ne peut pas être modifié."
                })

        super().save(*args, **kwargs)

        if not self.numero:
            self.numero = f"VTE-{self.pk:06d}"
            super().save(update_fields=['numero'])

    def __str__(self):
        return self.numero or "Nouvelle vente"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["entreprise", "numero"],
                condition=Q(entreprise__isnull=False),
                name="unique_numero_vente_par_entreprise",
            ),
        ]
        ordering = ['-date_vente']
        verbose_name = "Vente"
        verbose_name_plural = "Ventes"




class LigneVente(models.Model):

    vente = models.ForeignKey(
        Vente,
        on_delete=models.CASCADE,
        related_name='lignes'
    )

    article = models.ForeignKey(
        Article,
        on_delete=models.PROTECT,
        related_name='lignes_vente'
    )

    quantite = models.PositiveIntegerField(
    validators=[MinValueValidator(1)]
    )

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
        verbose_name = "Ligne de vente"
        verbose_name_plural = "Lignes de vente"
        
        

class PaiementVente(models.Model):

    MODES_PAIEMENT = [
        ('ESPECES', 'Espèces'),
        ('BANQUE', 'Banque'),
        ('MOBILE_MONEY', 'Mobile Money'),
    ]

    vente = models.ForeignKey(
        Vente,
        on_delete=models.PROTECT,
        related_name='paiements'
    )

    montant = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(1)]
    )

    mode_paiement = models.CharField(
        max_length=20,
        choices=MODES_PAIEMENT,
        default='ESPECES'
    )

    date_paiement = models.DateTimeField(
        auto_now_add=True
    )

    observation = models.TextField(
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.vente.numero} - {self.montant} FCFA"

    class Meta:
        ordering = ['-date_paiement']
        verbose_name = "Paiement de vente"
        verbose_name_plural = "Paiements des ventes"
