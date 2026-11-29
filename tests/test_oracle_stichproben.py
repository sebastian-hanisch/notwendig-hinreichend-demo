"""Orakel für die eingefrorene Stichprobentabelle.

Zweiter Rechenweg A: vollständige Aufzählung aller Stichproben bei n = 12 (scipy-Binomial und Multinomial).
Zweiter Rechenweg B: eigene Zerlegung mit scipy.stats.binom bei n = 100 und 1000.
Dazu: die gespeicherte Simulation (SplitMix64) liegt im Band um die exakten Werte, und die Datei lässt sich neu rechnen."""

import json
import math
from fractions import Fraction

import numpy as np
import pytest
from scipy.stats import binom, multinomial

import nuh_make_frozen_samples as M

FROZEN = json.loads(M.TARGET.read_text(encoding="utf-8"))
CASES = {c["key"]: c for c in FROZEN["cases"]}


def cells_of(case):
    return tuple(float(Fraction(v)) for v in case["cells"])


def full_enumeration(n, a, b, c, d, p0, p1):
    trial0 = binom.pmf(np.arange(n + 1), n, p0)
    trial1 = binom.pmf(np.arange(n + 1), n, p1)
    bad = 0.0
    for n11 in range(n + 1):
        for n10 in range(n - n11 + 1):
            for n01 in range(n - n11 - n10 + 1):
                n00 = n - n11 - n10 - n01
                weight = multinomial.pmf([n11, n10, n01, n00], n, [a, b, c, d])
                if weight == 0:
                    continue
                good = trial0[n01:n - n00 + 1].sum() * trial1[n11:n - n10 + 1].sum()
                bad += weight * (1.0 - good)
    return bad


def decomposition_scipy(n, a, b, c, d, p0, p1):
    """Zerlegung nach der Zahl m der Ausfalltage, Verteilungsfunktionen aus scipy."""
    px = a + b
    total = mass = 0.0
    below0 = np.concatenate(([0.0], binom.cdf(np.arange(n + 1), n, p0)))
    below1 = np.concatenate(([0.0], binom.cdf(np.arange(n + 1), n, p1)))
    for m in range(n + 1):
        pm = binom.pmf(m, n, px)
        if pm < 1e-14:
            continue
        u = n - m
        n01 = np.arange(u + 1)
        n11 = np.arange(m + 1)
        fits0 = float(np.dot(binom.pmf(n01, u, c / (c + d)), below0[n01 + m + 1] - below0[n01]))
        fits1 = float(np.dot(binom.pmf(n11, m, a / px), below1[n11 + u + 1] - below1[n11]))
        total += pm * fits0 * fits1
        mass += pm
    return 1.0 - total / mass


@pytest.mark.parametrize("key", list(CASES))
def test_werkzeug_gegen_volle_aufzaehlung_bei_n_12(key):
    cells = cells_of(CASES[key])
    assert M.exact_share(cells, 12, M.Binomial(12)) == pytest.approx(full_enumeration(12, *cells), abs=1e-10)


@pytest.mark.parametrize("key", list(CASES))
def test_eingefrorene_werte_gegen_scipy_bei_100_und_1000(key):
    cells = cells_of(CASES[key])
    for n in (100, 1000):
        assert CASES[key]["exact"][str(n)] == pytest.approx(decomposition_scipy(n, *cells), abs=1e-6)


def test_neurechnen_des_ganzen_exakten_teils():
    """Alle Fälle und alle drei Stichprobengrößen neu gerechnet, Band 1e-6 (kein Vergleich auf das letzte Bit)."""
    fresh = M.compute(with_simulation=False)
    stripped = {"cases": [{k: v for k, v in c.items() if k != "simulation"} for c in FROZEN["cases"]]}
    assert M.compare(stripped, fresh) == []


def test_zellen_der_datei_sind_die_der_demo():
    assert [c["key"] for c in FROZEN["cases"]] == [k for k, *_ in M.cases()]
    for (key, _, cells, shown), entry in zip(M.cases(), FROZEN["cases"]):
        assert entry["cells"] == [str(v) for v in cells] and entry["shown_in_app"] == shown
        assert entry["binding"] == M.binding_count(cells)
    assert [c["key"] for c in FROZEN["cases"] if c["shown_in_app"]] == ["rand20", "mitte30", "maschinentag"]


def test_simulation_im_band():
    reps = FROZEN["simulation"]["reps"]
    assert reps == M.REPS and FROZEN["simulation"]["seed"] == M.SEED
    for case in FROZEN["cases"]:
        for n, value in case["exact"].items():
            error = max(math.sqrt(value * (1 - value) / reps), 1 / reps)
            assert abs(case["simulation"][n] - value) <= 4.5 * error, (case["key"], n)


def test_simulation_neu_gezogen_fuer_eine_zelle():
    """Eine kleine Neuziehung mit anderem Zufalls-Seed liegt im Band."""
    cells = cells_of(CASES["rand20"])
    share = M.simulated_share(cells, 100, M.Binomial(100), M.SplitMix64(7), reps=20000)
    value = CASES["rand20"]["exact"]["100"]
    assert abs(share - value) <= 4.5 * math.sqrt(value * (1 - value) / 20000)


def test_grenzwert_ein_halb_nur_bei_einer_streuenden_grenze():
    """Eine Grenze mit Wert zwischen 0 und 1: der Anteil geht gegen 1/2 (hier bis n = 10 000 nachgerechnet).
    Zwei Grenzen: deutlich über 1/2. Eine Grenze ohne Streuung (c = p0 = 0): praktisch 0."""
    one = CASES["rand20"]["exact"]
    small = CASES["kleine_zelle"]["exact"]
    assert CASES["rand20"]["binding"] == CASES["kleine_zelle"]["binding"] == 1
    assert abs(one["10000"] - 0.5) < abs(one["1000"] - 0.5) < abs(one["100"] - 0.5) < 0.04
    assert abs(small["10000"] - 0.5) < abs(small["1000"] - 0.5) < abs(small["100"] - 0.5)
    assert small["100"] < 0.36
    for key in ("zwei_p1_15", "zwei_p1_95"):
        assert CASES[key]["binding"] == 2
        assert all(v > 0.70 for v in CASES[key]["exact"].values())
    assert CASES["ohne_streuung"]["binding"] == 1
    assert all(v < 1e-6 for v in CASES["ohne_streuung"]["exact"].values())
    assert CASES["mitte30"]["binding"] == 0 and CASES["maschinentag"]["binding"] == 0


def test_bedingung_allein_hat_die_geschlossene_form():
    """P(E0 < C) = (1 - P(Gleichstand)) / 2 für zwei unabhängige Binomialzahlen mit demselben p = 0,2 (Grenzfall p0 = c)."""
    binomial = M.Binomial(10000)
    for n in (100, 1000, 10000):
        pmf = binomial.pmf(n, 0.2)
        direct = float(np.dot(pmf, binomial.below(n, 0.2)[:n + 1]))
        assert direct == pytest.approx((1 - float(np.dot(pmf, pmf))) / 2, abs=1e-9)
