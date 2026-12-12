from io import BytesIO

from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


def generer_facture_pdf(vente):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # Styles
    titre = ParagraphStyle(
        "TitreFacture",
        parent=styles["Title"],
        fontSize=22,
        textColor=colors.HexColor("#0b3431"),
        alignment=1,
        spaceAfter=20,
    )

    normal = styles["Normal"]

    # En-tête
    elements.append(Paragraph("FACTURE DE VENTE", titre))

    elements.append(Paragraph(
        "<b>GESTION COMMERCIALE</b><br/>"
        "Bamako - Mali<br/>"
        "Tél : À renseigner",
        normal
    ))

    elements.append(Spacer(1, 15))

    # Informations de la vente
    client = vente.client.nom if vente.client else "Client comptoir"

    informations = [
        ["Facture :", vente.numero],
        ["Date :", vente.date_vente.strftime("%d/%m/%Y %H:%M")],
        ["Client :", client],
        ["Mode de paiement :", vente.get_mode_paiement_display()],
    ]

    tableau_infos = Table(informations, colWidths=[45 * mm, 110 * mm])

    tableau_infos.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e2f2ef")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))

    elements.append(tableau_infos)
    elements.append(Spacer(1, 20))

    # Articles vendus
    donnees = [
        ["Article", "Quantité", "Prix unitaire", "Total"]
    ]

    for ligne in vente.lignes.select_related("article").all():
        donnees.append([
            ligne.article.nom,
            str(ligne.quantite),
            f"{ligne.prix_unitaire:,.0f} FCFA",
            f"{ligne.sous_total:,.0f} FCFA",
        ])

    tableau_articles = Table(
        donnees,
        colWidths=[65 * mm, 25 * mm, 40 * mm, 40 * mm]
    )

    tableau_articles.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b3431")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#f1f5f9")
        ]),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))

    elements.append(tableau_articles)
    elements.append(Spacer(1, 20))

    # Résumé financier
    resume = [
        ["Montant total :", f"{vente.montant_total:,.0f} FCFA"],
        ["Montant payé :", f"{vente.montant_paye:,.0f} FCFA"],
        ["Reste à payer :", f"{vente.reste_a_payer:,.0f} FCFA"],
    ]

    tableau_resume = Table(
        resume,
        colWidths=[90 * mm, 80 * mm]
    )

    tableau_resume.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#334155")),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("PADDING", (0, 0), (-1, -1), 11),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
        ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#dcfce7")),
        ("TEXTCOLOR", (0, 2), (-1, 2), colors.HexColor("#166534")),
    ]))

    elements.append(tableau_resume)
    elements.append(Spacer(1, 30))

    elements.append(Paragraph(
        "Merci de votre confiance !",
        ParagraphStyle(
            "Merci",
            parent=styles["Normal"],
            alignment=1,
            textColor=colors.HexColor("#0b3431"),
            fontSize=12,
        )
    ))

    # Pied de page
    elements.append(Spacer(1, 20))

    ligne = Table(
        [[""]],
        colWidths=[170 * mm],
        rowHeights=[1]
    )

    ligne.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0b3431")),
    ]))

    elements.append(ligne)
    elements.append(Spacer(1, 12))

    elements.append(Paragraph(
        "<b>Merci de votre confiance !</b><br/>"
        "GESTION COMMERCIALE<br/>"
        "<font size='8' color='#64748b'>Document généré automatiquement.</font>",
        ParagraphStyle(
            "PiedFacture",
            parent=styles["Normal"],
            alignment=1,
            leading=17,
            textColor=colors.HexColor("#0b3431"),
        )
    ))

    # Génération du PDF
    document.build(elements)

    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/pdf"
    )

    response["Content-Disposition"] = (
        f'inline; filename="facture_{vente.numero}.pdf"'
    )

    return response