"""Generate text-only PDF career match reports using PathStep theme colors."""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO

from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .career_engine import score_as_percent

# Site :root tokens (backend/static/css/style.css) - 60/30/10 cream / navy-blue / coral
NAVY = HexColor("#1e3a8a")
BLUE = HexColor("#3b82f6")
BLUE_MID = HexColor("#2563eb")
BLUE_SOFT = HexColor("#eff6ff")
BLUE_BORDER = HexColor("#bfdbfe")
CORAL = HexColor("#f97316")
CORAL_DARK = HexColor("#ea580c")
CORAL_SOFT = HexColor("#ffedd5")
CORAL_BORDER = HexColor("#fdba74")
CREAM = HexColor("#fff7ed")
SURFACE = HexColor("#fffbf5")
INK = HexColor("#0f172a")
MUTED = HexColor("#475569")
ERROR = HexColor("#dc2626")
ERROR_SOFT = HexColor("#fee2e2")

STRENGTH_ACCENT = {
    "Excellent": NAVY,
    "Strong": BLUE,
    "Good": BLUE_MID,
    "Fair": CORAL,
    "Weak": ERROR,
}

DISCLAIMER = (
    "This PathStep report is advisory only. University cut-offs, HELSB decisions, "
    "and salary figures can change. Always verify with ECZ, HELSB, and the institutions listed."
)

PAGE_W, PAGE_H = A4
HEADER_H = 22 * mm
FOOTER_H = 12 * mm


def _strength_counts(matches: list[dict]) -> dict[str, int]:
    order = ["Excellent", "Strong", "Good", "Fair", "Weak"]
    counts = {label: 0 for label in order}
    for match in matches:
        label = (match.get("strength") or {}).get("label", "Fair")
        if label not in counts:
            counts[label] = 0
        counts[label] += 1
    return {k: v for k, v in counts.items() if v}


def _institution_lines(institutions: list) -> str:
    lines = []
    for inst in institutions or []:
        if isinstance(inst, dict):
            name = inst.get("name") or "Institution"
            website = inst.get("website") or ""
            lines.append(f"{name} - {website}" if website else name)
        else:
            lines.append(str(inst))
    return "<br/>".join(lines) if lines else "-"


def _format_grade(grade) -> str:
    try:
        value = int(grade)
    except (TypeError, ValueError):
        return str(grade)
    return "ABS" if value == 0 else str(value)


def _draw_page(canvas, doc):
    """Cream page, navy header, coral accent - same structure as the site chrome."""
    canvas.saveState()
    canvas.setFillColor(CREAM)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_H - HEADER_H, PAGE_W, HEADER_H, fill=1, stroke=0)
    canvas.setFillColor(CORAL)
    canvas.rect(0, PAGE_H - HEADER_H - 1.4 * mm, PAGE_W, 1.4 * mm, fill=1, stroke=0)

    canvas.setFillColor(white)
    canvas.setFont("Times-Bold", 16)
    canvas.drawString(18 * mm, PAGE_H - 13 * mm, "PathStep")
    canvas.setFillColor(BLUE_BORDER)
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(PAGE_W - 18 * mm, PAGE_H - 13 * mm, "Career Match Report")

    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, PAGE_W, FOOTER_H, fill=1, stroke=0)
    canvas.setFillColor(CORAL)
    canvas.rect(0, FOOTER_H, PAGE_W, 1.1 * mm, fill=1, stroke=0)
    canvas.setFillColor(white)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(18 * mm, 4.5 * mm, "PathStep  ·  Advisory guidance for Zambian Grade 12 students")
    canvas.drawRightString(PAGE_W - 18 * mm, 4.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _make_styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=base["Heading1"],
            fontName="Times-Bold",
            fontSize=18,
            leading=22,
            alignment=TA_LEFT,
            spaceAfter=2,
            textColor=NAVY,
        ),
        "subtitle": ParagraphStyle(
            "ReportSubtitle",
            parent=base["Normal"],
            fontSize=10,
            alignment=TA_LEFT,
            textColor=MUTED,
            spaceAfter=8,
        ),
        "heading": ParagraphStyle(
            "SectionHeading",
            parent=base["Heading2"],
            fontName="Times-Bold",
            fontSize=13,
            leading=16,
            textColor=NAVY,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontSize=10,
            leading=14,
            alignment=TA_LEFT,
            textColor=INK,
            spaceAfter=4,
        ),
        "justify": ParagraphStyle(
            "Justify",
            parent=base["Normal"],
            fontSize=10,
            leading=14,
            alignment=TA_JUSTIFY,
            textColor=INK,
            spaceAfter=4,
        ),
        "career_title": ParagraphStyle(
            "CareerTitle",
            parent=base["Heading3"],
            fontName="Times-Bold",
            fontSize=12,
            leading=15,
            textColor=NAVY,
            spaceBefore=0,
            spaceAfter=2,
        ),
        "meta": ParagraphStyle(
            "Meta",
            parent=base["Normal"],
            fontSize=9,
            leading=12,
            textColor=INK,
            spaceAfter=2,
        ),
        "muted": ParagraphStyle(
            "Muted",
            parent=base["Normal"],
            fontSize=9,
            leading=12,
            textColor=MUTED,
            spaceAfter=2,
        ),
        "note": ParagraphStyle(
            "Note",
            parent=base["Normal"],
            fontSize=8,
            leading=11,
            textColor=MUTED,
            spaceBefore=6,
            alignment=TA_JUSTIFY,
        ),
        "badge": ParagraphStyle(
            "Badge",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            alignment=TA_RIGHT,
            textColor=white,
            fontName="Helvetica-Bold",
        ),
        "field": ParagraphStyle(
            "FieldKicker",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            textColor=BLUE,
            fontName="Helvetica-Bold",
            spaceAfter=1,
        ),
        "disclaimer_box": ParagraphStyle(
            "DisclaimerBox",
            parent=base["Normal"],
            fontSize=8,
            leading=11,
            textColor=CORAL_DARK,
            alignment=TA_JUSTIFY,
        ),
        "cert_label": ParagraphStyle(
            "CertLabel",
            parent=base["Normal"],
            fontName="Times-Bold",
            fontSize=12,
            leading=15,
            textColor=NAVY,
            spaceAfter=2,
        ),
        "cert_body": ParagraphStyle(
            "CertBody",
            parent=base["Normal"],
            fontSize=9,
            leading=12,
            textColor=INK,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=white,
        ),
        "table_cell": ParagraphStyle(
            "TableCell",
            parent=base["Normal"],
            fontSize=9,
            textColor=INK,
        ),
    }


def _fit_score_label(match: dict) -> str:
    percent = match.get("score_percent")
    if percent is None:
        percent = score_as_percent(match.get("score"))
    if percent is None:
        return "-"
    return f"{int(percent)}%"


def _boxed(flowables, *, fill, border, accent=None, width=174 * mm):
    inner = [[flowable] for flowable in flowables]
    table = Table(inner, colWidths=[width - 8 * mm])
    commands = [
        ("BACKGROUND", (0, 0), (-1, -1), fill),
        ("BOX", (0, 0), (-1, -1), 0.7, border),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (0, 0), 8),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
        ("TOPPADDING", (0, 1), (-1, -2), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -2), 2),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    if accent is not None:
        commands.append(("LINEBEFORE", (0, 0), (0, -1), 4, accent))
        commands.append(("LEFTPADDING", (0, 0), (-1, -1), 12))
    table.setStyle(TableStyle(commands))
    return table


def _match_card(match: dict, index: int, styles: dict):
    strength_label = (match.get("strength") or {}).get("label", "Fair")
    accent = STRENGTH_ACCENT.get(strength_label, BLUE)
    field = (match.get("career_field") or "Career pathway").upper()
    header = Table(
        [
            [
                Paragraph(field, styles["field"]),
                Paragraph(strength_label, styles["badge"]),
            ],
            [
                Paragraph(
                    f"{index}. {match.get('career', 'Career')}",
                    styles["career_title"],
                ),
                "",
            ],
        ],
        colWidths=[132 * mm, 30 * mm],
    )
    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (1, 0), (1, 0), accent),
                ("LEFTPADDING", (1, 0), (1, 0), 6),
                ("RIGHTPADDING", (1, 0), (1, 0), 6),
                ("TOPPADDING", (1, 0), (1, 0), 3),
                ("BOTTOMPADDING", (1, 0), (1, 0), 3),
                ("ALIGN", (1, 0), (1, 0), "CENTER"),
                ("SPAN", (0, 1), (1, 1)),
                ("LEFTPADDING", (0, 0), (0, -1), 0),
                ("RIGHTPADDING", (0, 0), (0, -1), 4),
                ("TOPPADDING", (0, 0), (0, 0), 0),
            ]
        )
    )
    blocks = [header]
    blocks.append(
        Paragraph(
            f"<b>Fit score:</b> {_fit_score_label(match)} &nbsp;|&nbsp; "
            f"<b>Requirements:</b> {match.get('requirements_met', '-')}",
            styles["meta"],
        )
    )
    if match.get("description"):
        blocks.append(Paragraph(match["description"], styles["justify"]))
    blocks.append(
        Paragraph(
            f"<b>Salary (advisory):</b> {match.get('salary_range_zmw', 'Varies')}",
            styles["meta"],
        )
    )
    if match.get("salary_note"):
        blocks.append(Paragraph(match["salary_note"], styles["muted"]))
    blocks.append(
        Paragraph(
            f"<b>HELSB:</b> {match.get('helsb_label', 'Confirm HELSB coverage')}",
            styles["meta"],
        )
    )
    blocks.append(
        Paragraph(
            f"<b>Universities:</b><br/>{_institution_lines(match.get('institutions'))}",
            styles["meta"],
        )
    )
    if match.get("minimum_grade"):
        blocks.append(Paragraph(match["minimum_grade"], styles["muted"]))
    if match.get("scholarships"):
        blocks.append(
            Paragraph(
                f"<b>Scholarships / funding notes:</b> "
                f"{', '.join(str(s) for s in match['scholarships'])}",
                styles["meta"],
            )
        )
    return KeepTogether(
        [_boxed(blocks, fill=SURFACE, border=BLUE_BORDER, accent=accent), Spacer(1, 8)]
    )


def build_match_report_pdf(
    matches: list[dict],
    ecz_summary: dict | None = None,
    grades: dict | None = None,
    interests: list[str] | None = None,
) -> bytes:
    """
    Build a text-only PDF report of career matches.

    Images and card visuals are intentionally omitted.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=28 * mm,
        bottomMargin=18 * mm,
        title="PathStep Career Match Report",
        author="PathStep",
    )
    styles = _make_styles()
    story = []
    generated = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")

    story.append(Paragraph("Your career pathway", styles["title"]))
    story.append(Paragraph(f"Generated {generated}", styles["subtitle"]))
    story.append(
        _boxed(
            [Paragraph(DISCLAIMER, styles["disclaimer_box"])],
            fill=CORAL_SOFT,
            border=CORAL_BORDER,
            accent=CORAL,
        )
    )

    ecz_summary = ecz_summary or {}
    story.append(Paragraph("ECZ Points Summary", styles["heading"]))
    points = ecz_summary.get("points")
    strength = ecz_summary.get("strength") or {}
    if points is None:
        story.append(Paragraph("No ECZ points summary available.", styles["body"]))
    else:
        story.append(
            Paragraph(
                f"<b>Points:</b> {points} &nbsp;&nbsp; "
                f"<b>Strength:</b> {strength.get('label', '-')} &nbsp;&nbsp; "
                f"<b>Subjects counted:</b> {ecz_summary.get('subjects_counted', 0)}",
                styles["body"],
            )
        )
        story.append(
            Paragraph(
                f"<b>Method:</b> {ecz_summary.get('method', 'Best six subjects including English')}",
                styles["muted"],
            )
        )
        if strength.get("description"):
            story.append(Paragraph(strength["description"], styles["muted"]))

        certificate = ecz_summary.get("certificate") or {}
        if certificate.get("label"):
            eligible = bool(certificate.get("university_eligible"))
            cert_fill = BLUE_SOFT if eligible else CORAL_SOFT
            cert_border = BLUE_BORDER if eligible else CORAL_BORDER
            cert_accent = BLUE if eligible else CORAL
            story.append(Spacer(1, 6))
            story.append(
                _boxed(
                    [
                        Paragraph("ECZ award", styles["field"]),
                        Paragraph(str(certificate["label"]), styles["cert_label"]),
                        Paragraph(
                            "Universities can consider this sitting"
                            if eligible
                            else "Not typically considered by universities",
                            styles["muted"],
                        ),
                        Paragraph(certificate.get("summary") or "", styles["cert_body"]),
                    ],
                    fill=cert_fill,
                    border=cert_border,
                    accent=cert_accent,
                )
            )

        subjects = ecz_summary.get("subjects") or []
        if subjects:
            rows = [
                [
                    Paragraph("Subject", styles["table_header"]),
                    Paragraph("Grade", styles["table_header"]),
                    Paragraph("Band", styles["table_header"]),
                ]
            ]
            for subject in subjects:
                rows.append(
                    [
                        Paragraph(str(subject.get("subject", "")), styles["table_cell"]),
                        Paragraph(_format_grade(subject.get("grade", "")), styles["table_cell"]),
                        Paragraph(str(subject.get("band", "")), styles["table_cell"]),
                    ]
                )
            table = Table(rows, colWidths=[90 * mm, 30 * mm, 40 * mm])
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                        ("TEXTCOLOR", (0, 0), (-1, 0), white),
                        ("BACKGROUND", (0, 1), (-1, -1), SURFACE),
                        ("FONTSIZE", (0, 0), (-1, -1), 9),
                        ("GRID", (0, 0), (-1, -1), 0.4, BLUE_BORDER),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]
                )
            )
            story.append(Spacer(1, 6))
            story.append(table)

    if grades:
        story.append(Paragraph("Grades Submitted", styles["heading"]))
        grade_bits = [
            f"{subject}: {_format_grade(grade)}"
            for subject, grade in sorted(grades.items())
        ]
        story.append(Paragraph("; ".join(grade_bits), styles["body"]))

    if interests:
        story.append(Paragraph("Selected Interests", styles["heading"]))
        story.append(Paragraph(", ".join(interests), styles["body"]))

    story.append(Paragraph("Career Match Overview", styles["heading"]))
    if not matches:
        story.append(
            Paragraph("No career matches were found for these grades.", styles["body"])
        )
    else:
        counts = _strength_counts(matches)
        breakdown = ", ".join(f"{count} {label}" for label, count in counts.items())
        story.append(
            Paragraph(
                f"<b>{len(matches)}</b> career match{'es' if len(matches) != 1 else ''} found"
                + (f" - {breakdown}." if breakdown else "."),
                styles["body"],
            )
        )
        story.append(Paragraph("Career Matches", styles["heading"]))
        for index, match in enumerate(matches, start=1):
            story.append(_match_card(match, index, styles))

    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "End of report - PathStep · Smart Career Guide for Zambian Grade 12 students.",
            styles["note"],
        )
    )

    doc.build(story, onFirstPage=_draw_page, onLaterPages=_draw_page)
    return buffer.getvalue()
