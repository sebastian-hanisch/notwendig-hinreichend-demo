"""PDF-Bericht zur gewählten Einstellung (fpdf2, Kernschrift Helvetica: nur Latin-1)."""

from fpdf import FPDF

import nuh_bounds as B
import nuh_constants as C
import nuh_evaluation as E
import nuh_format as F

REPLACEMENTS = {
    "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "≤": "<=", "≥": ">=", "≈": "~", "−": "-", "–": "-", "—": "-",
    "…": "...", "€": "EUR", "→": "->", "**": "",
}


def clean(text: str) -> str:
    """Zeichen außerhalb von Latin-1 ersetzen und Markdown-Fettung entfernen."""
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text


def setting_lines(an: E.Analysis) -> list[str]:
    s = an.settings
    if an.is_model:
        return [f"Datenquelle: {C.SOURCE_LABELS[s.source]}",
                f"Anteil voller Tage {s.share} %, Ausfallrate ruhig {s.rate_calm} %, voll {s.rate_full} %, "
                f"Stillstand {s.down}, Frist {s.deadline}"]
    return [f"Datenquelle: {C.SOURCE_LABELS[s.source]} (Tage je 100)",
            f"Ausfalltage {s.x}, davon spät {s.x_late}; spät ohne Ausfall (beobachtet) {s.nx_late}; "
            f"im Versuch spät ohne Ausfall {s.exp0}, mit Ausfall {s.exp1}"]


def data_lines(an: E.Analysis) -> list[str]:
    d = an.data

    def pct(v):
        return f"{F.percent(v, 2)} %"

    return [f"Beobachtung (Anteil aller Tage): Ausfall spät {pct(d.a)}, Ausfall pünktlich {pct(d.b)}, "
            f"kein Ausfall spät {pct(d.c)}, kein Ausfall pünktlich {pct(d.d)}",
            f"Versuch (spät): ohne Ausfall {pct(d.p0)}, mit Ausfall {pct(d.p1)}"]


def report_sections(an: E.Analysis, day_choice: str = "unbekannt") -> list[tuple[str, list[str]]]:
    """Inhalt des Berichts als (Überschrift, Absätze); dieselben Verdikt-Funktionen wie in der App."""
    sections = [("Einstellung", setting_lines(an))]
    if an.data is not None:
        sections.append(("Daten", data_lines(an)))
    main = [E.verdict_main(an, sample_pointer=E.SAMPLE_POINTER_REPORT)[1]]
    if an.status != E.OK:
        sections.append(("Kernfrage: Lag es am Ausfall?", main))
        return sections
    note = E.knapp_note(an.bounds)
    interval = f"PN aus Beobachtung und Versuch: {F.interval(an.bounds)}"
    sections.append(("Kernfrage: Lag es am Ausfall?", [interval, *main, *([note] if note else [])]))
    states = []
    for row in E.state_rows(an):
        states.append(f"{row['label']}: {F.interval(row['bounds']) if row['bounds'] else row['note']}")
    ps = B.ps_bounds(an.data)
    states.append(f"PS: {F.interval(ps) if ps else B.UNDEFINED}; PNS: {F.interval(B.pns_bounds(an.data))}")
    states.append(E.verdict_naive(an)[1])
    if an.settings.mono:
        states.append(E.verdict_monotony(an)[1])
    sections.append(("Was weiß man? Informationsstände", states))
    ratios = B.risk_ratios(an.data)
    ratio_lines = [f"Beobachtung {F.ratio(ratios['beobachtung'])}, Versuch {F.ratio(ratios['versuch'])}, "
                   f"Ausfalltage r1/r0 {F.ratio(ratios['ausfalltage'])}", E.verdict_ratio(an)[1]]
    ratio_lines += [text for _, text in E.ratio_additions(an)]
    sections.append(("Risikoverhältnisse", ratio_lines))
    sections.append(("Tagestyp", [E.verdict_daytype(an, day_choice)[1]]))
    return sections


def build_pdf(an: E.Analysis, day_choice: str = "unbekannt") -> bytes:
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    def paragraph(text, size=10, style="", height=5.0):
        pdf.set_font("Helvetica", style, size)
        pdf.multi_cell(0, height, clean(text), new_x="LMARGIN", new_y="NEXT")

    paragraph("Notwendig oder hinreichend: Lag es am Ausfall?", 15, "B", 8)
    paragraph(f"{C.LEITFRAGE} Auf dieser Seite geht es um die Daten.", 10, "I")
    paragraph("Alle Modelle und Zahlen sind ausgedacht. Keine Zahl ist eine Haftungs-, Rechts- oder Medizinaussage.", 9)
    for heading, lines in report_sections(an, day_choice):
        pdf.ln(2.5)
        paragraph(heading, 12, "B", 6)
        for line in lines:
            paragraph(line)
    return bytes(pdf.output())
