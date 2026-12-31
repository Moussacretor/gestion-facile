from decimal import Decimal

from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone
import uuid


def initialiser_soldes_ouverture(apps, schema_editor):
    """Préserve le solde existant en isolant les mouvements déjà comptabilisés."""
    Compte = apps.get_model("tresorerie", "CompteTresorerie")
    Mouvement = apps.get_model("tresorerie", "MouvementTresorerie")
    alias = schema_editor.connection.alias

    for compte in Compte.objects.using(alias).all().iterator():
        mouvements = Mouvement.objects.using(alias).filter(compte_id=compte.pk)
        entrees = sum(
            (montant for montant in mouvements.filter(type_mouvement="ENTREE").values_list("montant", flat=True)),
            Decimal("0"),
        )
        sorties = sum(
            (montant for montant in mouvements.filter(type_mouvement="SORTIE").values_list("montant", flat=True)),
            Decimal("0"),
        )
        compte.solde_initial = compte.solde - entrees + sorties
        compte.save(update_fields=["solde_initial"], using=alias)

    # Les mouvements historiques liés à un encaissement proviennent déjà du module ventes.
    Mouvement.objects.using(alias).filter(paiement_vente__isnull=False).update(origine="VENTE")


class Migration(migrations.Migration):
    dependencies = [
        ("achats", "0002_paiementachat"),
        ("tresorerie", "0001_initial"),
        ("ventes", "0004_paiementvente"),
    ]

    operations = [
        migrations.AddField(
            model_name="comptetresorerie",
            name="date_creation",
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="comptetresorerie",
            name="solde_initial",
            field=models.DecimalField(decimal_places=0, default=0, max_digits=15),
        ),
        migrations.AddField(
            model_name="mouvementtresorerie",
            name="origine",
            field=models.CharField(
                choices=[
                    ("MANUELLE", "Opération manuelle"),
                    ("VENTE", "Paiement de vente"),
                    ("ACHAT", "Paiement d'achat"),
                    ("TRANSFERT", "Transfert entre comptes"),
                    ("ANNULATION", "Annulation d'opération"),
                ],
                default="MANUELLE",
                max_length=12,
            ),
        ),
        migrations.AddField(
            model_name="mouvementtresorerie",
            name="reference",
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name="mouvementtresorerie",
            name="transfert_id",
            field=models.UUIDField(blank=True, db_index=True, null=True),
        ),
        migrations.AddField(
            model_name="mouvementtresorerie",
            name="paiement_achat",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="mouvement_tresorerie",
                to="achats.paiementachat",
            ),
        ),
        migrations.AddField(
            model_name="mouvementtresorerie",
            name="mouvement_origine",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="annulation",
                to="tresorerie.mouvementtresorerie",
            ),
        ),
        migrations.RunPython(initialiser_soldes_ouverture, migrations.RunPython.noop),
        migrations.AlterModelOptions(
            name="mouvementtresorerie",
            options={
                "ordering": ["-date_mouvement", "-id"],
                "verbose_name": "Mouvement de trésorerie",
                "verbose_name_plural": "Mouvements de trésorerie",
            },
        ),
    ]
