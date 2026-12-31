from django.db import models
from utilisateurs.models import Entreprise


class Client(models.Model):
    entreprise = models.ForeignKey(
        Entreprise,
        on_delete=models.PROTECT,
        related_name="clients",
    )
    nom = models.CharField(max_length=150)
    telephone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    adresse = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nom

    class Meta:
        ordering = ['nom']
        verbose_name = "Client"
        verbose_name_plural = "Clients"
