from django.db import models


class Fournisseur(models.Model):

    nom = models.CharField(max_length=150)

    telephone = models.CharField(max_length=20, blank=True)

    email = models.EmailField(blank=True)

    adresse = models.TextField(blank=True)

    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nom

    class Meta:
        ordering = ['nom']
        verbose_name = "Fournisseur"
        verbose_name_plural = "Fournisseurs"