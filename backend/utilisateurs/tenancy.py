from rest_framework import serializers


# Les modèles sans FK directe héritent toujours du tenant via leur parent.
CHAMPS_TENANT_PAR_MODELE = {
    "articles.article": "entreprise_id",
    "clients.client": "entreprise_id",
    "fournisseurs.fournisseur": "entreprise_id",
    "ventes.vente": "entreprise_id",
    "achats.achat": "entreprise_id",
    "stocks.inventaire": "entreprise_id",
    "tresorerie.comptetresorerie": "entreprise_id",
    "stocks.mouvementstock": "article__entreprise_id",
    "stocks.ligneinventaire": "inventaire__entreprise_id",
    "achats.paiementachat": "achat__entreprise_id",
    "tresorerie.mouvementtresorerie": "compte__entreprise_id",
}


def filtrer_queryset_entreprise(queryset, entreprise_id):
    """Limite un queryset au tenant de session, y compris pour les objets enfants."""
    if entreprise_id is None:
        return queryset.none()

    modele = queryset.model._meta.label_lower
    champ_tenant = CHAMPS_TENANT_PAR_MODELE.get(modele)
    if champ_tenant is None:
        # Un modèle non répertorié ne doit jamais retomber sur un queryset global.
        return queryset.none()
    return queryset.filter(**{champ_tenant: entreprise_id})


def obtenir_entreprise_id(objet):
    """Lit le tenant direct ou le tenant du parent d'une ligne métier."""
    if objet is None:
        return None

    # L'entreprise injectée par un ViewSet est déjà le tenant de référence.
    if getattr(getattr(objet, "_meta", None), "model_name", None) == "entreprise":
        return objet.pk

    entreprise_id = getattr(objet, "entreprise_id", None)
    if entreprise_id is not None:
        return entreprise_id

    for relation in ("article", "vente", "achat", "inventaire", "compte"):
        parent = getattr(objet, relation, None)
        entreprise_id = getattr(parent, "entreprise_id", None)
        if entreprise_id is not None:
            return entreprise_id
    return None


def valider_meme_entreprise(*objets):
    """Refuse une relation qui mélange un objet d'un autre tenant ou sans tenant."""
    objets_presents = [objet for objet in objets if objet is not None]
    entreprises = {obtenir_entreprise_id(objet) for objet in objets_presents}
    if len(entreprises) > 1:
        raise serializers.ValidationError(
            "Tous les objets liés doivent appartenir à la même entreprise."
        )
