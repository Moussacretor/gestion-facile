from decimal import Decimal

from django.db import migrations


COMPTES_PAR_MODE = {
    "ESPECES": "CAISSE",
    "BANQUE": "BANQUE",
    "MOBILE_MONEY": "MOBILE_MONEY",
}


def rapprocher_anciens_paiements(apps, schema_editor):
    """Ajoute au journal les anciens paiements d'achat sans changer les soldes courants."""
    Compte = apps.get_model("tresorerie", "CompteTresorerie")
    Mouvement = apps.get_model("tresorerie", "MouvementTresorerie")
    Paiement = apps.get_model("achats", "PaiementAchat")
    alias = schema_editor.connection.alias

    # Les anciens paiements n'avaient pas d'écriture de trésorerie ; leur mode indique le compte métier.
    for paiement in Paiement.objects.using(alias).select_related("achat").iterator():
        type_compte = COMPTES_PAR_MODE.get(paiement.mode_paiement)
        compte = Compte.objects.using(alias).filter(type_compte=type_compte).first()
        if compte is None or Mouvement.objects.using(alias).filter(paiement_achat_id=paiement.pk).exists():
            continue

        mouvement = Mouvement.objects.using(alias).create(
            compte_id=compte.pk,
            type_mouvement="SORTIE",
            montant=paiement.montant,
            libelle=f"Paiement historique de l'achat {paiement.achat.numero}",
            origine="ACHAT",
            reference=paiement.achat.numero,
            paiement_achat_id=paiement.pk,
        )
        # auto_now_add conserve le moment de migration ; on remplace par la date réelle du paiement.
        Mouvement.objects.using(alias).filter(pk=mouvement.pk).update(
            date_mouvement=paiement.date_paiement
        )

    # Le solde d'ouverture compense les anciens mouvements déjà inclus dans le solde historique.
    for compte in Compte.objects.using(alias).all().iterator():
        entrees = sum(
            Mouvement.objects.using(alias)
            .filter(compte_id=compte.pk, type_mouvement="ENTREE")
            .values_list("montant", flat=True),
            Decimal("0"),
        )
        sorties = sum(
            Mouvement.objects.using(alias)
            .filter(compte_id=compte.pk, type_mouvement="SORTIE")
            .values_list("montant", flat=True),
            Decimal("0"),
        )
        compte.solde_initial = compte.solde - entrees + sorties
        compte.save(update_fields=["solde_initial"], using=alias)


class Migration(migrations.Migration):
    dependencies = [
        ("achats", "0002_paiementachat"),
        ("tresorerie", "0003_alter_mouvementtresorerie_date_mouvement"),
    ]

    operations = [
        migrations.RunPython(rapprocher_anciens_paiements, migrations.RunPython.noop),
    ]
