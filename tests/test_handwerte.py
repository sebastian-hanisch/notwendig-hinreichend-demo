"""Handwerte: die hundert Tage vollständig von Hand, die Familie um p0, das Gegenbeispiel zum Risikoverhältnis und die Randfälle."""

import re
from fractions import Fraction as F

import pytest

import nuh_bounds as B
import nuh_constants as C
import nuh_evaluation as E
import nuh_format as Fmt
import nuh_pdf_export as PDF
import nuh_scenario as S
import nuh_tables as T
import nuh_visualization as V


def own(x=20, x_late=15, nx_late=20, exp0=30, exp1=60, **kwargs):
    return E.analyse(S.Settings(source=C.SOURCE_OWN, x=x, x_late=x_late, nx_late=nx_late, exp0=exp0, exp1=exp1, **kwargs))


def test_hundert_tage_von_hand():
    an = own()
    d = an.data
    assert (d.a, d.b, d.c, d.d) == (F(15, 100), F(5, 100), F(20, 100), F(60, 100))
    assert d.q == F(35, 100) and d.exposed == F(20, 100)
    assert B.r1_exposed(d) == F(15, 20)
    assert B.r0_exposed(d) == F(10, 20)                       # 30 ohne Ausfall spät, 20 davon Tage ohne Ausfall
    ratios = B.risk_ratios(d)
    assert ratios == {"beobachtung": F(15, 20) / F(20, 80), "versuch": F(60, 30), "ausfalltage": F(15, 10)}
    assert tuple(ratios.values()) == (3, 2, F(3, 2))
    assert an.bounds == (F(15 - 10, 15), F(15 - 5, 15))        # Überschneidung 10 bzw. 5
    assert B.ps_bounds(d) == (F(5, 12), F(3, 4))
    assert B.pns_bounds(d) == (F(3, 10), F(11, 20))
    assert B.naive_bounds(d) == ((F(3, 4) - F(1, 4)) / F(3, 4), 1) == (F(2, 3), 1)
    assert B.trial_case_bounds(d) == (F(1, 2), 1)
    assert B.monotone_pn(d) == F(35 - 30, 15) == F(1, 3) == 1 - 1 / ratios["ausfalltage"]
    assert B.judgement(an.bounds) == B.OFFEN and E.main_case(an) == B.OFFEN


def test_zwei_karten_ueberschneidung():
    d = own().data
    assert T.overlap_range(d) == (F(15 + 10 - 20, 100), F(10, 100))
    low, high = T.overlap_range(d)
    assert T.pn_of(T.type_table(d, low)) == F(2, 3) and T.pn_of(T.type_table(d, high)) == F(1, 3)
    for k in range(5, 11):
        table = T.type_table(d, F(k, 100))
        assert T.pn_of(table) == F(15 - k, 15)
        assert T.six_numbers(table) == {"a": d.a, "b": d.b, "c": d.c, "d": d.d, "p0": d.p0, "p1": d.p1}
        assert min(table.values()) >= 0 and sum(table.values()) == 1
    with pytest.raises(ValueError):
        T.type_table(d, F(11, 100))


def test_die_zwei_typentabellen_zu_denselben_daten():
    """Zellen in Tagen von 100, Schlüssel (x, y0, y1)."""
    unten = {(1, 1, 1): 10, (1, 0, 1): 5, (1, 0, 0): 5, (1, 1, 0): 0, (0, 1, 1): 20, (0, 1, 0): 0, (0, 0, 1): 25, (0, 0, 0): 35}
    oben = {(1, 1, 1): 5, (1, 0, 1): 10, (1, 1, 0): 5, (1, 0, 0): 0, (0, 1, 1): 20, (0, 1, 0): 0, (0, 0, 1): 25, (0, 0, 0): 35}
    for table, value in ((unten, F(1, 3)), (oben, F(2, 3))):
        shares = {k: F(v, 100) for k, v in table.items()}
        assert T.six_numbers(shares) == {"a": F(15, 100), "b": F(5, 100), "c": F(20, 100), "d": F(60, 100),
                                         "p0": F(30, 100), "p1": F(60, 100)}
        assert T.pn_of(shares) == value
    assert sum(T.helped_by_group({k: F(v, 100) for k, v in unten.items()})) == 0           # monoton
    assert T.helped_by_group({k: F(v, 100) for k, v in oben.items()}) == (F(5, 100), 0)


@pytest.mark.parametrize(
    "p0, bounds, urteil",
    [(20, (1, 1), B.JA), (25, (F(2, 3), 1), B.JA), (30, (F(1, 3), F(2, 3)), B.OFFEN), (35, (0, F(1, 3)), B.NEIN),
     (40, (0, 0), B.NEIN)],
)
def test_nur_eine_zahl_verstellt(p0, bounds, urteil):
    an = own(exp0=p0)
    assert an.status == E.OK and an.bounds == bounds and B.judgement(an.bounds) == urteil


def test_schwellen_der_familie_um_p0():
    urteile = {}
    for p0 in range(101):
        an = own(exp0=p0)
        if an.status == E.OK:
            urteile[p0] = B.judgement(an.bounds)
    assert sorted(urteile) == list(range(20, 41))                       # 19 und 41 passen nicht zur Beobachtung
    assert [p for p, u in urteile.items() if u == B.JA] == list(range(20, 28))
    assert [p for p, u in urteile.items() if u == B.OFFEN] == list(range(28, 33))
    assert [p for p, u in urteile.items() if u == B.NEIN] == list(range(33, 41))
    for p0 in (19, 41):
        assert own(exp0=p0).status == E.CONTRADICTION
    refuted = [p for p in urteile if B.monotone_status(own(exp0=p).data) == "widerlegt"]
    assert refuted == list(range(36, 41))


def test_p1_aendert_pn_nicht_aber_ps_und_den_anderen_fall():
    values, ratios, ps_values, pns_values, monotone = [], [], set(), set(), []
    for p1 in range(101):
        an = own(exp1=p1)
        if an.status != E.OK:
            continue
        values.append(p1)
        assert an.bounds == (F(1, 3), F(2, 3))
        ratios.append(B.risk_ratios(an.data)["versuch"])
        ps_values.add(B.ps_bounds(an.data))
        pns_values.add(B.pns_bounds(an.data))
        if B.monotone_status(an.data) != "widerlegt":
            monotone.append(p1)
    assert values == list(range(15, 96))
    assert (min(ratios), max(ratios)) == (F(1, 2), F(19, 6))
    assert len(ps_values) > 1 and len(pns_values) > 1
    assert monotone == list(range(35, 96))                      # mit der Annahme widerlegt jedes p1 unter 35 die Zahlen
    assert B.trial_case_bounds(own(exp1=95).data)[0] == F(13, 19)


def test_gegenbeispiel_versuchs_rr_ueber_zwei():
    an = own(nx_late=4, exp0=18, exp1=45)
    ratios = B.risk_ratios(an.data)
    assert (ratios["beobachtung"], ratios["versuch"], ratios["ausfalltage"]) == (15, F(5, 2), F(15, 14))
    assert an.bounds == (F(1, 15), F(2, 5))
    assert B.judgement(an.bounds) == B.NEIN and E.ratio_case(an) == "nein_obere"
    assert any("zufällige Zuteilung seines Ausfalls ist nicht vorausgesetzt" in t for _, t in E.ratio_additions(an))


def test_exogen_rr_ueber_zwei_reicht_aber_ist_nicht_noetig():
    """p0 = 1/2, p1 = 3/5 (RR 6/5): zwei Typentabellen mit demselben Versuch, PN 1/6 und 5/6 (Anteile nie, nur mit, nur ohne, immer)."""
    for weights, value in (((F(4, 10), F(1, 10), 0, F(5, 10)), F(1, 6)), ((0, F(5, 10), F(4, 10), F(1, 10)), F(5, 6))):
        nie, nur_mit, nur_ohne, immer = weights
        assert nur_mit + immer == F(3, 5) and nur_ohne + immer == F(1, 2) and sum(weights) == 1
        assert nur_mit / (nur_mit + immer) == value
    assert B.exo_bounds(F(3, 5), F(1, 2)) == (F(1, 6), F(5, 6))


def test_der_versuch_engt_nichts_ein_wenn_r1_klein():
    an = own(x_late=5, exp0=30, exp1=40)
    assert (B.r1_exposed(an.data), B.r0_exposed(an.data)) == (F(5, 20), F(10, 20))
    assert an.bounds == (0, 1) and E.main_case(an) == "ohne_wirkung"


def test_rand_monotonie_und_nicht_definiert():
    assert E.main_case(own(exp0=20)) == "punkt_rand"
    assert E.main_case(own(x_late=20, exp0=25)) == "punkt_alle_spaet"        # jeder Ausfalltag spät, r0 = 5/20
    assert own(x_late=20, exp0=25).bounds == (F(3, 4), F(3, 4))
    assert own(x_late=0, exp1=60).status == E.UNDEFINED                      # kein verspäteter Ausfalltag
    assert own(x=0, x_late=0, exp0=20, exp1=60).status == E.UNDEFINED         # keine Ausfalltage: p0 muss gleich c sein
    assert own(x=0, x_late=0, exp0=30, exp1=60).status == E.CONTRADICTION
    assert own(x_late=25).status == E.INPUT_ERROR                            # 25 spät von 20 Ausfalltagen
    assert own(nx_late=90).status == E.INPUT_ERROR                           # 90 spät von 80 Tagen ohne Ausfall
    nur_ausfall = own(x=100, x_late=60, nx_late=0, exp0=30, exp1=60)
    assert nur_ausfall.status == E.OK and B.naive_bounds(nur_ausfall.data) is None
    assert B.risk_ratios(nur_ausfall.data)["beobachtung"] == B.UNDEFINED
    assert B.ps_bounds(nur_ausfall.data) is None
    ohne_puenktliche = own(nx_late=80, exp0=85, exp1=95)
    assert ohne_puenktliche.status == E.OK and B.ps_bounds(ohne_puenktliche.data) is None


def test_balken_nur_versuch_an_den_raendern():
    assert B.experiment_only_bounds(own(x_late=15, nx_late=0, exp0=0, exp1=60).data) == (1, 1)
    voll = own(x_late=15, nx_late=80, exp0=100, exp1=95)
    assert voll.status == E.OK and B.experiment_only_bounds(voll.data) == (0, 0)
    assert B.experiment_only_bounds(own().data) == (0, 1)


def test_schranke_genau_ein_halb():
    """PN in [1/2; 1]: das Urteil ist offen, der Text sagt, dass weniger als die Hälfte ausgeschlossen ist."""
    an = own(x_late=10, x=20, nx_late=20, exp0=25, exp1=60)
    assert an.bounds == (F(1, 2), 1) and E.main_case(an) == B.OFFEN
    kind, text = E.verdict_main(an)
    assert kind == "info" and "Weniger als die Hälfte ist ausgeschlossen." in text
    assert B.risk_ratios(an.data)["ausfalltage"] == 2 and E.ratio_case(an) == "garantiert_nichts"
    assert "kann unter" not in E.verdict_ratio(an)[1]
    assert E.knapp_note(an.bounds) == "**Knapp:** Die untere Schranke liegt genau auf 1/2."
    obere = own(x_late=10, x=20, nx_late=20, exp0=35, exp1=60)             # r0 = 15/20, r1 = 1/2: obere Schranke genau 1/2
    assert obere.bounds == (0, F(1, 2)) and B.judgement(obere.bounds) == B.NEIN
    assert "nicht mehr als die Hälfte" in E.verdict_main(obere)[1]


def test_p0_30_p1_20_erzwingt_tage_ohne_ausfall():
    an = own(exp1=20)
    assert an.status == E.OK
    assert B.forced_helped(an.data) == (0, F(15, 100))
    low, high = T.overlap_range(an.data)
    unten_ohne_helfer = T.type_table(an.data, high)                         # Ausfalltage: keiner wird pünktlich
    assert T.helped_by_group(unten_ohne_helfer)[0] == 0
    assert "An keinem Ausfalltag" in E.line_exposed(an, unten_ohne_helfer)[1]
    assert "Monotonie gilt dann nicht" not in E.line_exposed(an, unten_ohne_helfer)[1]
    text = E.line_unexposed(an)[1]
    assert "mindestens 15,0 % aller Tage" in text and "Monotonie ist widerlegt" in text


def test_knapp_nur_innerhalb_von_einem_hundertstel():
    assert B.near_half((F(49, 100), F(9, 10))) == ("untere", F(1, 100))
    assert B.near_half((F(489, 1000), F(9, 10))) is None
    assert B.near_half((F(1, 10), F(51, 100))) == ("obere", F(1, 100))
    assert B.near_half((F(1, 10), F(511, 1000))) is None


def test_anzeige_rundet_nach_aussen_und_verschleiert_die_haelfte_nicht():
    assert Fmt.interval((F(1, 3), F(2, 3)), 3) == "[0,333; 0,667]"
    assert Fmt.interval((F(0), F(1))) == "[0; 1]"
    assert Fmt.dec_down(F(500001, 1000000), 4) == "0,500001"               # nie als 0,5000 zeigen
    assert Fmt.dec_up(F(499999, 1000000), 4) == "0,499999"
    assert Fmt.percent_down(F(500004, 1000000)) == "50,0004"
    assert Fmt.percent(F(1, 100000)) == "0,001"
    assert Fmt.ratio(F(20001, 10000)) == "2,0001" and Fmt.ratio(F(2)) == "2,00"
    assert Fmt.interval_pair((F(1, 2), F(7, 10)), (F(1, 2), F(70001, 100000)))[0] != \
        Fmt.interval_pair((F(1, 2), F(7, 10)), (F(1, 2), F(70001, 100000)))[1]


def test_bruchanzeige():
    assert Fmt.interval_fraction((F(1, 3), F(2, 3))) == "[1/3; 2/3]"
    assert Fmt.interval_fraction((F(1, 1000), F(2, 3))) is None


# --- PN-Punkte und Hover-Werte ----------------------------------------------------------------------------------------------------------------

PUNKT_ALLE_SPAET = {"x": 31, "x_late": 31, "nx_late": 56, "exp0": 79, "exp1": 58}        # PN = 8/31, Fehlrechnung der Punkt 13/69


def report_text(an):
    return "\n".join(line for _, lines in PDF.report_sections(an) for line in lines)


def main_bar(an):
    return V.bar_label(next(row for row in E.state_rows(an) if row["key"] == "beide"))


def test_pn_punkt_mit_monotonie_erscheint_nicht_als_intervall():
    an = own(mono=True)
    assert main_bar(an) == "Beobachtung und Versuch, mit Annahme: ≈ 0,333"
    assert "mit Annahme: ≈ 0,333" in report_text(an) and "[0,333; 0,334]" not in report_text(an)


def test_pn_punkt_bei_lauter_spaeten_ausfalltagen_erscheint_nicht_als_intervall():
    an = own(**PUNKT_ALLE_SPAET)
    assert E.main_case(an) == "punkt_alle_spaet" and an.bounds == (F(8, 31), F(8, 31))
    assert main_bar(an) == "Beobachtung und Versuch: ≈ 0,258"
    report = report_text(an)
    assert "PN aus Beobachtung und Versuch: ≈ 0,258" in report
    assert "0,259" not in report and "0,189" not in report                       # auch die Fehlrechnung ist hier ein Punkt
    assert E.verdict_main(an)[1].startswith("Weil jeder Ausfalltag spät war, ist **PN = 1 − r0 ≈ 0,258**")
    assert E.verdict_ratio(an)[1].startswith("**PN ≈ 0,258:** Das Nein folgt aus der oberen Schranke")
    assert "Die Fehlrechnung ergibt ≈ 0,188." in E.verdict_naive(an)[1]
    assert "dem richtigen Ergebnis PN ≈ 0,258" in E.verdict_naive(an)[1]
    assert Fmt.bound_texts(an.bounds, 3) == ("≈ 0,258", "≈ 0,258")


def test_pn_punkt_im_maschinentag_bei_bekanntem_vollem_tag():
    """Stillstand 4, Frist 2: am vollen Tag ist jeder Ausfalltag spät, PN für diesen Fall also ein Punkt."""
    an = E.analyse(S.Settings(down=4, deadline=2))
    text = E.verdict_daytype(an, "voll")[1]
    assert "Für diese Gruppe ist PN ≈ 0,2614:" in text and "0,2615" not in text
    bar = V.bar_label(next(row for row in E.daytype_rows(an, "voll") if row["key"] == "voll"))
    assert bar == "Fall an vollem Tag: ≈ 0,261"


def test_exakt_darstellbare_punkte_und_echte_intervalle_bleiben_wie_bisher():
    assert Fmt.interval((F(1), F(1))) == "[1; 1]" and Fmt.interval((F(1, 4), F(1, 4))) == "[0,250; 0,250]"
    assert Fmt.bound_texts((F(1), F(1)), 3) == ("1", "1")
    assert Fmt.interval((F(1, 3), F(2, 3))) == "[0,333; 0,667]" and Fmt.bound_texts((F(1, 3), F(2, 3)), 3) == ("0,333", "0,667")


def hover_text(trace, index):
    """Die Anzeige beim Überfahren, wie Plotly sie aus Vorlage und Daten bildet (Dezimalkomma)."""
    template = trace.hovertemplate.split("<extra>")[0]
    if "%{customdata}" in template:
        return template.replace("%{customdata}", trace.customdata[index])
    return template.replace("%{y:.3f}", f"{trace.y[index]:.3f}".replace(".", ","))


def check_hover(text, side, bounds):
    value = F(re.search(r"\d+(?:,\d+)?", text).group().replace(",", "."))
    real = bounds[side]
    if bounds[0] == bounds[1]:
        assert abs(value - real) <= F(5, 10000) and ("≈" in text) == (value != real), (text, real)
    elif side == 0:
        assert value <= real < value + F(1, 1000), (text, real)                    # untere Schranke abgerundet
    else:
        assert value - F(1, 1000) < real <= value, (text, real)                    # obere Schranke aufgerundet


@pytest.mark.parametrize("settings", [S.Settings(), S.Settings(source=C.SOURCE_OWN), S.Settings(source=C.SOURCE_OWN, **PUNKT_ALLE_SPAET)],
                         ids=["maschinentag", "hundert_tage", "punktkurve"])
def test_hover_der_kurven_folgt_der_rundungsregel(settings):
    an = E.analyse(settings)
    for which in ("p0", "p1"):
        points = E.curve_points(an, which)
        lower, upper, now = V.build_curve(points, getattr(an.data, which), an.bounds, which).data
        for index, (_, low, high) in enumerate(points):
            check_hover(hover_text(lower, index), 0, (low, high))
            check_hover(hover_text(upper, index), 1, (low, high))
        for side in (0, 1):
            check_hover(hover_text(now, side), side, an.bounds)
    marked = V.build_interval_bars([{"label": "Marke", "bounds": an.bounds, "note": None, "style": "main", "marker": F(1, 3)}])
    assert "diese Aufteilung: ≈ 0,333<extra></extra>" in [trace.hovertemplate for trace in marked.data]
