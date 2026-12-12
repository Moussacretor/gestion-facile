from django.db import models
class Article(models.Model):


    reference = models.CharField(
        max_length=20,
        unique=True,
        blank=True
    )

    nom = models.CharField(
        max_length=150
    )

    unite = models.CharField(
        max_length=30,
        default="pièce"
    )

    est_un_service = models.BooleanField(
        default=False
    )

    prix_vente = models.PositiveBigIntegerField(default=0)

    cout_achat_initial = models.PositiveBigIntegerField(
        null=True,
        blank=True
    )

    stock_minimum = models.PositiveIntegerField(default=0)

    actif = models.BooleanField(
        default=True
    )

    date_creation = models.DateTimeField(
        auto_now_add=True
    )

    date_modification = models.DateTimeField(
        auto_now=True
    )

    def save(self, *args, **kwargs):
        if not self.reference:
            dernier_article = (
                Article.objects
                .filter(reference__startswith="ART-")
                .order_by("-id")
                .first()
            )

            prochain_numero = (
                dernier_article.id + 1
                if dernier_article
                else 1
            )

            self.reference = f"ART-{prochain_numero:05d}"

        super().save(*args, **kwargs)

    @property
    def stock_disponible(self):
        entrees = self.mouvements_stock.filter(
            type_mouvement="ENTREE"
        ).aggregate(
            total=models.Sum("quantite")
        )["total"] or 0

        sorties = self.mouvements_stock.filter(
            type_mouvement="SORTIE"
        ).aggregate(
            total=models.Sum("quantite")
        )["total"] or 0

        return entrees - sorties

    def __str__(self):
        return f"{self.reference} - {self.nom}"

    class Meta:
        ordering = ["-date_creation"]
        verbose_name = "Article"
        verbose_name_plural = "Articles"

