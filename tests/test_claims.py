"""Jede Zahl der README wird hier nachgerechnet; zusätzlich muss die genannte Zeichenfolge in README oder App-Text stehen."""

import itertools
import re
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

import pytest

import nuh_bounds as B
import nuh_constants as C
import nuh_evaluation as E
import nuh_format as Fmt
import nuh_scenario as S
import nuh_texts as TX

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def says(*fragments):
    for fragment in fragments:
        assert fragment in README, fragment


def thousands(n: int) -> str:
    return f"{n:,}".replace(",", " ")


# --- Maschinentag-Raster ----------------------------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def grid():
    """Zählungen über alle Reglerstellungen des Maschinentags."""
    counts = Counter()
    ranges = (range(C.DOWN_MIN, C.DOWN_MAX + 1), range(C.DEADLINE_MIN, C.DEADLINE_MAX + 1),
              range(C.SHARE_MIN, C.SHARE_MAX + 1, C.SHARE_STEP), range(C.RATE_MIN, C.RATE_MAX + 1, C.RATE_STEP),
              range(C.RATE_MIN, C.RATE_MAX + 1, C.RATE_STEP))
    for down, deadline, share, calm, full in itertools.product(*ranges):
        data = S.model_data(share, calm, full, down, deadline)
        counts["stellungen"] += 1
        bounds = B.pn_bounds(data)
        verdict = B.judgement(bounds)
        assert B.compatible(data) and data.a > 0
        counts["punkt oder [0;1]"] += B.point_kind(data) is not None or bounds == (0, 1)
        counts["monotonie nicht offen"] += B.monotone_status(data) != "offen"
        counts["urteil " + verdict] += 1
        counts["knapp"] += B.near_half(bounds) is not None
        ratio = B.risk_ratios(data)["ausfalltage"]
        counts["r1/r0 ueber 2 genau bei ja"] += B.over_two(ratio) == (verdict == B.JA)
        naive = B.naive_bounds(data)
        counts["naiv gleich"] += naive == bounds
        counts["naiv gleich bei anderen raten"] += (naive == bounds) != (calm == full)
        strat = B.stratified_bounds(data)
        counts["untere bewegt"] += strat[0] != bounds[0]
        counts["breiter"] += strat[1] > bounds[1]
        counts["tag " + E.daytype_effect(bounds, strat)] += 1
        counts["tag urteil geaendert"] += B.judgement(strat) != verdict
        for day in data.day_types:
            counts[(day.name, verdict, B.judgement(B.day_type_bounds(day)))] += 1
    return counts


def test_raster_des_maschinentags(grid):
    n = grid["stellungen"]
    assert n == 51984 == 9 * 19 * 19 * 16
    assert grid["r1/r0 ueber 2 genau bei ja"] == n
    assert (grid["naiv gleich"], grid["naiv gleich bei anderen raten"]) == (2736, 0)
    assert grid["knapp"] == 2162
    assert (grid["untere bewegt"], grid["breiter"], grid["tag urteil geaendert"]) == (0, 0, 0)
    assert (grid["tag unveraendert"], grid["tag enger_gleich"], grid["tag enger_wechsel"]) == (35739, 16245, 0)
    assert grid[("voll", B.JA, B.NEIN)] == 628 and grid[("ruhig", B.NEIN, B.JA)] == 5250
    says(thousands(n), thousands(35739), thousands(16245), "**Urteil geändert in 0**", thousands(2736), thousands(2162),
         "in 628 Stellungen", thousands(5250))


def test_raster_erreicht_punkt_leeres_intervall_und_widerlegte_monotonie_nie(grid):
    """README: Diese Fälle liefert der Maschinentag in den Reglergrenzen nicht."""
    assert grid["punkt oder [0;1]"] == 0 and grid["monotonie nicht offen"] == 0
    says("So sind Fälle erreichbar, die der Maschinentag in den Reglergrenzen nicht liefert")


def test_wann_das_intervall_null_bis_eins_oder_ein_punkt_ist():
    """[0; 1] genau für r1 <= r0 <= 1 - r1; Punkt genau für r0 in {0, 1} oder r1 = 1 (alle Brüche bis 12 Ausfalltage)."""
    count = 0
    for m in range(1, 13):
        for late in range(1, m + 1):
            for k0 in range(m + 1):
                count += 1
                r1, r0 = F(late, m), F(k0, m)
                data = S.Data(a=F(late, m), b=F(m - late, m), c=F(0), d=F(0), p0=r0, p1=r1)
                bounds = B.pn_bounds(data)
                assert (bounds == (0, 1)) == (r1 <= r0 <= 1 - r1)
                assert (bounds[0] == bounds[1]) == (r0 in (0, 1) or r1 == 1)
    assert count == 728
    example = E.analyse(S.Settings(**C.PRESETS["Der Versuch engt nichts ein"]))
    assert (B.r1_exposed(example.data), B.r0_exposed(example.data)) == (F(5, 20), F(10, 20)) and example.bounds == (0, 1)
    says("r1 ≤ r0 ≤ 1 − r1", "5 von 20 Ausfalltagen spät, 10 wären ohne Ausfall spät")


def preset_analysis(name):
    return E.analyse(S.Settings(**C.PRESETS[name]))


def test_voreinstellung_des_maschinentags():
    an = E.analyse(S.Settings())
    d = an.data
    shares = [Fmt.percent(v, 2) for v in (d.a, d.b, d.c, d.d, d.p0, d.p1)]
    assert shares == ["20,27", "4,73", "16,56", "58,44", "26,57", "69,19"]
    assert Fmt.percent(d.exposed, 1) == "25,0"
    ratios = {k: Fmt.ratio(v) for k, v in B.risk_ratios(d).items()}
    assert ratios == {"beobachtung": "3,67", "versuch": "2,60", "ausfalltage": "2,03"}
    assert Fmt.interval(an.bounds) == "[0,5064; 0,7398]" and B.judgement(an.bounds) == B.JA
    assert Fmt.dec(B.near_half(an.bounds)[1], 4) == "0,0064"
    assert Fmt.interval(B.naive_bounds(d), 4) == "[0,7276; 0,9610]"
    assert E.naive_relation(an.bounds, B.naive_bounds(d)) == "überlappt"
    assert Fmt.interval(B.stratified_bounds(d), 4) == "[0,5064; 0,6626]"
    assert Fmt.interval(B.trial_case_bounds(d), 3) == "[0,615; 1]"
    assert Fmt.interval(B.ps_bounds(d), 3) == "[0,553; 0,838]"
    assert Fmt.interval(B.pns_bounds(d), 3) == "[0,426; 0,640]"
    assert B.monotone_pn(d) == an.bounds[0]                                   # Monotonie-Punkt = untere Schranke
    says(*(s + " %" for s in shares), "3,67 (Beobachtung)", "2,60 (Versuch)", "2,03 (Ausfalltage)", "[0,5064; 0,7398]", "Abstand 0,0064",
         "[0,7276; 0,9610]", "[0,5064; 0,6626]", "[0,615; 1]", "[0,553; 0,838]", "[0,426; 0,640]")


def test_tagestafel_bei_stillstand_2_und_frist_3():
    data = S.model_data(30, 10, 60, 2, 3)
    rows = {t.name: (Fmt.dec(t.p0, 4), Fmt.dec(t.p1, 4), Fmt.ratio(t.p1 / t.p0), Fmt.interval(B.day_type_bounds(t), 4))
            for t in data.day_types}
    assert rows["ruhig"] == ("0,1696", "0,6070", "3,58", "[0,7205; 1]")
    assert rows["voll"] == ("0,4899", "0,8901", "1,82", "[0,4496; 0,5731]")
    for other in ((10, 5, 5), (90, 95, 5), (50, 40, 80)):                     # hängt nicht an Anteil und Ausfallraten
        again = S.model_data(*other, 2, 3)
        assert [(t.p0, t.p1) for t in again.day_types] == [(t.p0, t.p1) for t in data.day_types]
    says("p0 = 0,1696, p1 = 0,6070, Versuchs-RR 3,58, PN [0,7205; 1]", "p0 = 0,4899, p1 = 0,8901, Versuchs-RR 1,82, PN [0,4496; 0,5731]")


def test_weitere_presets():
    short = preset_analysis("Kurze Frist")
    naive = B.naive_bounds(short.data)
    assert Fmt.interval(short.bounds, 3) == "[0,292; 0,363]" and Fmt.interval(naive, 3) == "[0,458; 0,529]"
    assert (B.judgement(short.bounds), B.judgement(naive)) == (B.NEIN, B.OFFEN) and naive[0] > short.bounds[1]
    same = preset_analysis("Gleiche Ausfallraten")
    assert same.bounds == B.naive_bounds(same.data) and Fmt.interval(same.bounds, 3) == "[0,615; 1]"
    refuted = preset_analysis("Monotonie widerlegt")
    assert refuted.bounds == (0, F(2, 15)) and Fmt.interval(refuted.bounds, 3) == "[0; 0,134]"
    assert sum(B.forced_helped(refuted.data)) == F(3, 100)
    says("[0,292; 0,363]", "[0,458; 0,529]", "[0; 0,134]", "mindestens 3 %")


def test_anzeigerundung_gegen_kaufmaennische_rundung():
    """README, 'Anzeigerundung': die kaufmännisch gerundeten Werte."""
    d = E.analyse(S.Settings()).data

    def nearest(iv):
        return tuple(round(float(v), 3) for v in iv)

    assert nearest(B.trial_case_bounds(d)) == (0.616, 1.0)
    assert nearest(B.ps_bounds(d)) == (0.554, 0.837)
    assert nearest(B.pns_bounds(d)) == (0.426, 0.639)
    assert nearest(preset_analysis("Gleiche Ausfallraten").bounds) == (0.616, 1.0)
    says("statt [0,616; 1]", "statt [0,554; 0,837]", "statt [0,426; 0,639]")


def test_hundert_tage_mit_tagestyp_stehen_so_in_der_readme():
    assert C.HUNDRED_BY_TYPE == {"voll": (11, 1, 16, 12, 25, 30), "ruhig": (4, 4, 4, 48, 5, 30)}
    says("Ausfall 11 spät / 1 pünktlich, ohne Ausfall 16 / 12, Versuch 25 und 30 spät", "4 / 4, 4 / 48, Versuch 5 und 30",
         "[2/11; 3/11]", "[3/4; 1]", "**[1/3; 7/15]**")
    assert B.counted_strata_bounds(C.HUNDRED_BY_TYPE.values()) == (F(1, 3), F(7, 15))
    assert "40 volle und 60 ruhige Tage" in TX.OTHER_DATA_CAN_DECIDE and "[1/3; 7/15]" in TX.OTHER_DATA_CAN_DECIDE


def test_stichprobentabelle_der_readme():
    frozen = TX.load_frozen()
    rows = [line for line in README.splitlines() if re.match(r"\| (Hundert Tage|Maschinentag, Vor|15 / 5 /)", line)]
    assert len(rows) == len(frozen["cases"]) == 9
    for line, case in zip(rows, frozen["cases"]):
        cells = [c.strip() for c in line.strip("|").split("|")]
        assert int(cells[1]) == case["binding"], line
        assert cells[2:] == [TX.share_text(case["exact"][str(n)]) for n in (100, 1000, 10000)], (case["key"], cells)
    assert frozen["simulation"] == {"generator": "SplitMix64 (nuh_rng.py)", "seed": 90417, "reps": 100000}
    says("100 000 Ziehungen je Zelle, Zufalls-Seed 90417")


def test_app_zeigt_drei_zeilen_der_stichprobentabelle():
    table = TX.sample_table_markdown(TX.load_frozen())
    assert table.splitlines()[2:] == [
        "| Hundert Tage, p0 = 20 % | 46,5 % | 48,9 % | 49,6 % |",
        "| Hundert Tage, p0 = 30 % | 10,1 % | 0,0001 % | unter 0,0001 % |",
        "| Maschinentag (Voreinstellung) | 4,4 % | unter 0,0001 % | unter 0,0001 % |",
    ]


def test_die_seite_zieht_keinen_zufall():
    """README und App: kein Zufall. Die App-Module importieren weder den eigenen Generator noch ein Zufallsmodul."""
    import ast
    modules = [p for p in ROOT.glob("*.py") if p.name != "nuh_rng.py"]
    assert len(modules) > 10
    for path in modules:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not [n for n in names if n.split(".")[0] in ("random", "secrets", "nuh_rng", "numpy")], (path.name, names)


def test_testumfang_der_verdikte():
    import test_verdicts as V
    assert len(V.EDGES) + 1500 == 1520
    assert len(list(V.O.compositions(10, 4))) * 11 * 11 == 34606
    assert sum(len(v) for v in V.SMALL.values()) == 19448
    says("34 606", "1 520", "19 448", "729 Dauerfolgen")


def test_textstellen_der_app_mit_zahlen():
    """Zahlen in festen App-Texten, die aus der Rechnung folgen."""
    hundred = E.analyse(S.Settings(source=C.SOURCE_OWN))
    assert {k: v for k, v in B.risk_ratios(hundred.data).items()} == {"beobachtung": 3, "versuch": 2, "ausfalltage": F(3, 2)}
    machine = B.risk_ratios(E.analyse(S.Settings()).data)
    assert tuple(Fmt.ratio(v) for v in machine.values()) == ("3,67", "2,60", "2,03")
    assert "3,67, 2,60 und 2,03, hier 3, 2 und 1,5" in TX.HOW_INTRO
    assert "15 + 10 − 20 = **5**" in TX.HOW_STEPS and "5 bis 10 von 15" in TX.HOW_STEPS
    assert "PN höchstens 1/8" in TX.ONLY_TRIAL_NOTE
    assert "0,3, 0,5 oder 0,2" in TX.MATH_MACHINE_TEXT and "(0, 1, 3, 4, 6, 8)" in TX.MATH_MACHINE_TEXT.replace("voll ", "")
    assert [C.DURATIONS[k] for k in (1, 2, 3)] == [F(3, 10), F(1, 2), F(1, 5)]
    assert C.ARRIVALS == {"ruhig": (0, 2, 4, 6, 8, 10), "voll": (0, 1, 3, 4, 6, 8)}
