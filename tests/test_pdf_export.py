"""PDF: baut für jedes Preset, die blockierten Fälle und alle Tagestyp-Wahlen; Inhalt über die Berichtsabschnitte geprüft."""

import pytest

import nuh_constants as C
import nuh_evaluation as E
import nuh_pdf_export as PDF
import nuh_scenario as S


def everything():
    cases = [(name, S.Settings(**p)) for name, p in C.PRESETS.items()]
    cases += [("unpassend", S.Settings(source="eigen", x=10, x_late=11)),
              ("widerspruch", S.Settings(source="eigen", exp0=19)),
              ("undefiniert", S.Settings(source="eigen", x_late=0)),
              ("nur_ausfalltage", S.Settings(source="eigen", x=100, x_late=60, nx_late=0, exp0=30, exp1=60)),
              ("mono_erzwungen", S.Settings(source="eigen", nx_late=0, exp0=0, mono=True)),
              ("ecke", S.Settings(share=90, rate_calm=95, rate_full=5, down=4, deadline=2, mono=True))]
    return cases


@pytest.mark.parametrize("name, settings", everything(), ids=[n for n, _ in everything()])
def test_pdf_baut_und_alle_texte_sind_latin_1(name, settings):
    an = E.analyse(settings)
    for choice in E.DAY_CHOICES:
        sections = PDF.report_sections(an, choice)
        for heading, lines in sections:
            for text in (heading, *lines):
                PDF.clean(text).encode("latin-1")                      # sonst stürzt fpdf2 mit der Kernschrift ab
        blob = PDF.build_pdf(an, choice)
        assert blob.startswith(b"%PDF") and len(blob) > 1200


def test_bericht_nennt_kernfrage_verdikt_und_stand():
    an = E.analyse(S.Settings())
    flat = "\n".join(text for _, lines in PDF.report_sections(an) for text in lines)
    assert E.verdict_main(an)[1] in flat and E.knapp_note(an.bounds) in flat
    assert "PN aus Beobachtung und Versuch: [0,5064; 0,7398]" in flat
    assert E.verdict_ratio(an)[1] in flat and E.verdict_daytype(an, "unbekannt")[1] in flat
    blocked = PDF.report_sections(E.analyse(S.Settings(source="eigen", exp0=19)))
    assert [h for h, _ in blocked] == ["Einstellung", "Daten", "Kernfrage: Lag es am Ausfall?"]


def test_bericht_verweist_auf_keinen_abschnitt_den_er_nicht_hat():
    """Der Abschnitt „Wo die Annahmen enden“ steht nur in der App; verweist der Bericht darauf, sagt er das."""
    mentions = 0
    for name, settings in everything():
        sections = PDF.report_sections(E.analyse(settings))
        assert "Wo die Annahmen enden" not in [heading for heading, _ in sections]
        for _, lines in sections:
            for line in lines:
                assert "unten," not in line, (name, line)
                if "Wo die Annahmen enden" in line:
                    mentions += 1
                    assert "in der App im Abschnitt „Wo die Annahmen enden“" in line, (name, line)
    assert mentions > 0                                                    # der Randfall ist unter den geprüften Eingaben


def test_clean_entfernt_markdown_und_sonderzeichen():
    assert PDF.clean("**a** ≤ b ≥ c ≈ d – „e“ ‚f‘ …") == 'a <= b >= c ~ d - "e" \'f\' ...'
