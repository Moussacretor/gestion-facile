
from django.db import models
from django.core.exceptions import ValidationError


class MouvementStock(models.Model):

    TYPE_MOUVEMENT = [
        ("ENTREE", "Entrée de stock"),
        ("SORTIE", "Sortie de stock"),
    ]

    article = models.ForeignKey(
        "articles.Article",
        on_delete=models.PROTECT,
        related_name="mouvements_stock",
        verbose_name="Article",
    )

    type_mouvement = models.CharField(
        max_length=10,
        choices=TYPE_MOUVEMENT,
        verbose_name="Type de mouvement",
    )

    quantite = models.PositiveIntegerField(
        verbose_name="Quantité"
    )

    motif = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Motif",
    )

    date_mouvement = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date du mouvement",
    )

    def clean(self):
        if self.quantite is not None and self.quantite <= 0:
            raise ValidationError({
                "quantite": "La quantité doit être supérieure à zéro."
            })

        if self.type_mouvement == "SORTIE" and self.article_id:
            if self.quantite is not None:
                stock_disponible = self.article.stock_disponible

                if stock_disponible < self.quantite:
                    raise ValidationError({
                        "quantite": (
                            f"Stock insuffisant. "
                            f"Stock disponible : {stock_disponible}."
                        )
                    })

    def __str__(self):
        return (
            f"{self.article} - "
            f"{self.get_type_mouvement_display()} - "
            f"{self.quantite}"
        )

    class Meta:
        ordering = ["-date_mouvement"]
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"


class Inventaire(models.Model):

    entreprise = models.ForeignKey(
        "utilisateurs.Entreprise",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="inventaires",
    )

    STATUTS = [
        ("BROUILLON", "En cours"),
        ("VALIDE", "Validé"),
    ]

    nom = models.CharField(
        max_length=150,
        verbose_name="Nom de l'inventaire"
    )

    statut = models.CharField(
        max_length=10,
        choices=STATUTS,
        default="BROUILLON",
        verbose_name="Statut"
    )

    date_creation = models.DateTimeField(
        auto_now_add=True
    )

    date_validation = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return self.nom

    class Meta:
        ordering = ["-date_creation"]
        verbose_name = "Inventaire"
        verbose_name_plural = "Inventaires"


class LigneInventaire(models.Model):

    inventaire = models.ForeignKey(
        Inventaire,
        on_delete=models.CASCADE,
        related_name="lignes"
    )

    article = models.ForeignKey(
        "articles.Article",
        on_delete=models.PROTECT,
        related_name="lignes_inventaire"
    )

    stock_theorique = models.PositiveIntegerField(
        default=0,
        verbose_name="Stock théorique"
    )

    quantite_comptee = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Quantité comptée"
    )

    @property
    def ecart(self):
        if self.quantite_comptee is None:
            return None

        return self.quantite_comptee - self.stock_theorique

    def __str__(self):
        return f"{self.article.nom} - {self.inventaire.nom}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["inventaire", "article"],
                name="unique_article_par_inventaire"
            )
        ]
        verbose_name = "Ligne d'inventaire"
        verbose_name_plural = "Lignes d'inventaire"
