from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


DEVISES_PRIS_EN_CHARGE = (("XOF", "Franc CFA BCEAO"),)


def valider_devise(value):
    """Refuse les devises non prises en charge par Gestion Facile."""
    if value not in dict(DEVISES_PRIS_EN_CHARGE):
        raise ValidationError("La devise doit être un code pris en charge, actuellement XOF.")


class Entreprise(models.Model):
    """Entreprise cliente dont les données seront isolées des autres tenants."""

    nom = models.CharField(max_length=180)
    active = models.BooleanField(default=True)
    devise = models.CharField(
        max_length=3,
        choices=DEVISES_PRIS_EN_CHARGE,
        default="XOF",
        validators=[valider_devise],
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nom

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(devise__in=["XOF"]),
                name="entreprise_devise_pris_en_charge",
            ),
        ]
        ordering = ["nom", "id"]
        verbose_name = "Entreprise"
        verbose_name_plural = "Entreprises"


class AppartenanceEntreprise(models.Model):
    """Rôle d'un utilisateur dans une entreprise donnée, indépendant des autres."""

    ADMINISTRATEUR = "ADMINISTRATEUR"
    GERANT = "GERANT"
    VENDEUR = "VENDEUR"

    ROLES = [
        (ADMINISTRATEUR, "Administrateur d'entreprise"),
        (GERANT, "Gérant"),
        (VENDEUR, "Vendeur"),
    ]

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="appartenances_entreprise",
    )
    entreprise = models.ForeignKey(
        Entreprise,
        on_delete=models.PROTECT,
        related_name="appartenances",
    )
    role = models.CharField(max_length=20, choices=ROLES)
    active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.utilisateur} — {self.entreprise} ({self.role})"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["utilisateur", "entreprise"],
                name="unique_appartenance_utilisateur_entreprise",
            ),
        ]
        indexes = [
            models.Index(fields=["entreprise", "active", "role"]),
        ]
        ordering = ["entreprise__nom", "utilisateur__username"]
        verbose_name = "Appartenance à une entreprise"
        verbose_name_plural = "Appartenances aux entreprises"
