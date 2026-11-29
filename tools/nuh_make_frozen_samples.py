"""Rechnet die Stichprobentabelle vor und friert sie als nuh_frozen_samples.json ein.

Frage: Wie oft widerspricht eine Stichprobe dem Modell? Beobachtung mit n Tagen, Versuch mit je n Tagen ohne und mit Ausfall, alle drei
unabhängig. 'Widerspruch' = keine Typentabelle erzeugt beide Stichproben (c <= p0 <= 1-d und a <= p1 <= 1-b verletzt).

Rechenweg A (exakt bis auf Gleitkomma): Zerlegung nach der Zahl m der Ausfalltage in der Beobachtung; dann sind die späten Tage mit und
ohne Ausfall unabhängig binomialverteilt, und die beiden Bedingungen werden unabhängig.
Rechenweg B (Gegenprobe): Simulation mit dem eigenen SplitMix64-Generator (Binomialzüge durch Umkehrung der Verteilungsfunktion).

Aufruf:  python tools/nuh_make_frozen_samples.py            schreibt die Datei
         python tools/nuh_make_frozen_samples.py --check    rechnet neu und vergleicht (Toleranz 1e-6 exakt, 1e-4 Simulation)
"""

import argparse
import json
import math
import sys
from bisect import bisect_right
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import nuh_scenario as S  # noqa: E402
from nuh_rng import SplitMix64  # noqa: E402

TARGET = ROOT / "nuh_frozen_samples.json"
STAND = "2026-11-28"
SIZES = (100, 1000, 10000)
SEED = 90417
REPS = 100_000


def _days(a, b, c, d, p0, p1):
    return tuple(Fraction(v, 100) for v in (a, b, c, d, p0, p1))


def cases():
    """(Schlüssel, Bezeichnung, (a, b, c, d, p0, p1), in der App gezeigt)."""
    m = S.model_data(30, 10, 60, 2, 3)
    return [
        ("rand20", "Hundert Tage mit p0 = 20 % (eine Grenze liegt an, PN = 1)", _days(15, 5, 20, 60, 20, 60), True),
        ("mitte30", "Hundert Tage mit p0 = 30 % (keine Grenze liegt an)", _days(15, 5, 20, 60, 30, 60), True),
        ("maschinentag", "Maschinentag, Voreinstellung", (m.a, m.b, m.c, m.d, m.p0, m.p1), True),
        ("h25", "Hundert Tage mit p0 = 25 %", _days(15, 5, 20, 60, 25, 60), False),
        ("rr", "Preset Versuchs-RR 2,5 (15/5/4/76; 18 und 45)", _days(15, 5, 4, 76, 18, 45), False),
        ("kleine_zelle", "Kleine Zelle (15/5/1/79) mit p0 = 1 % (eine Grenze liegt an)", _days(15, 5, 1, 79, 1, 60), False),
        ("zwei_p1_15", "Zwei Grenzen liegen an: p0 = 20 % und p1 = 15 %", _days(15, 5, 20, 60, 20, 15), False),
        ("zwei_p1_95", "Zwei Grenzen liegen an: p0 = 20 % und p1 = 95 %", _days(15, 5, 20, 60, 20, 95), False),
        ("ohne_streuung", "c = p0 = 0 (15/5/0/80): die anliegende Grenze streut nicht", _days(15, 5, 0, 80, 0, 60), False),
    ]


def binding_count(cells) -> int:
    """Wie viele der vier Verträglichkeitsbedingungen mit Gleichheit gelten."""
    a, b, c, d, p0, p1 = cells
    return sum((c == p0, p0 == 1 - d, a == p1, p1 == 1 - b))


class Binomial:
    """Binomialverteilungen mit Zwischenspeicher."""

    def __init__(self, largest: int):
        self.logfact = np.array([math.lgamma(k + 1) for k in range(largest + 1)])
        self.pmfs: dict = {}
        self.cdfs: dict = {}

    def pmf(self, n: int, p: float) -> np.ndarray:
        key = (n, p)
        if key not in self.pmfs:
            out = np.zeros(n + 1)
            if p <= 0.0:
                out[0] = 1.0
            elif p >= 1.0:
                out[n] = 1.0
            else:
                k = np.arange(n + 1)
                out = np.exp(self.logfact[n] - self.logfact[: n + 1] - self.logfact[: n + 1][::-1] + k * math.log(p)
                             + (n - k) * math.log1p(-p))
            self.pmfs[key] = out
        return self.pmfs[key]

    def below(self, n: int, p: float) -> np.ndarray:
        """below[k] = P(E < k) für k = 0..n+1."""
        return np.concatenate(([0.0], np.cumsum(self.pmf(n, p))))

    def cdf_list(self, n: int, p: float) -> list:
        key = (n, p)
        if key not in self.cdfs:
            self.cdfs[key] = np.cumsum(self.pmf(n, p)).tolist()
        return self.cdfs[key]


def exact_share(cells, n: int, binom: Binomial) -> float:
    """Rechenweg A: Anteil der widersprechenden Stichprobenpaare."""
    a, b, c, d, p0, p1 = (float(v) for v in cells)
    late_exposed, late_unexposed = a / (a + b), c / (c + d)
    below0, below1 = binom.below(n, p0), binom.below(n, p1)
    weights = binom.pmf(n, a + b)
    ok = mass = 0.0
    for m in np.nonzero(weights > 1e-15)[0]:
        m = int(m)
        u = n - m
        n01 = np.arange(u + 1)
        fits0 = np.dot(binom.pmf(u, late_unexposed), below0[n01 + m + 1] - below0[n01])     # n01 <= E0 <= n01 + m
        n11 = np.arange(m + 1)
        fits1 = np.dot(binom.pmf(m, late_exposed), below1[n11 + u + 1] - below1[n11])        # n11 <= E1 <= n11 + u
        ok += weights[m] * fits0 * fits1
        mass += weights[m]
    return float(min(1.0, max(0.0, 1.0 - ok / mass)))


def simulated_share(cells, n: int, binom: Binomial, rng: SplitMix64, reps: int = REPS) -> float:
    """Rechenweg B: Stichproben ziehen und die vier Ungleichungen an den gezählten Tagen prüfen."""
    a, b, c, d, p0, p1 = (float(v) for v in cells)
    late_exposed, late_unexposed = a / (a + b), c / (c + d)

    def draw(size, p):
        cdf = binom.cdf_list(size, p)
        return min(size, bisect_right(cdf, rng.random()))

    bad = 0
    for _ in range(reps):
        m = draw(n, a + b)
        n11 = draw(m, late_exposed)
        n01 = draw(n - m, late_unexposed)
        n10, n00 = m - n11, n - m - n01
        e0, e1 = draw(n, p0), draw(n, p1)
        if not (n01 <= e0 <= n - n00 and n11 <= e1 <= n - n10):
            bad += 1
    return bad / reps


def compute(with_simulation: bool = True) -> dict:
    binom = Binomial(max(SIZES))
    rng = SplitMix64(SEED)
    rows = []
    for key, label, cells, shown in cases():
        entry = {"key": key, "label": label, "cells": [str(v) for v in cells], "binding": binding_count(cells), "shown_in_app": shown,
                 "exact": {str(n): exact_share(cells, n, binom) for n in SIZES}}
        if with_simulation:
            entry["simulation"] = {str(n): simulated_share(cells, n, binom, rng) for n in SIZES}
            binom.pmfs.clear()
            binom.cdfs.clear()
        rows.append(entry)
    return {"quelle": "tools/nuh_make_frozen_samples.py", "stand": STAND, "sizes": list(SIZES),
            "simulation": {"generator": "SplitMix64 (nuh_rng.py)", "seed": SEED, "reps": REPS}, "cases": rows}


def standard_error(share: float, reps: int = REPS) -> float:
    return max(math.sqrt(share * (1.0 - share) / reps), 1.0 / reps)


def compare(old: dict, new: dict) -> list[str]:
    problems = []
    if [c["key"] for c in old["cases"]] != [c["key"] for c in new["cases"]]:
        return ["andere Fälle"]
    for frozen, fresh in zip(old["cases"], new["cases"]):
        if frozen["cells"] != fresh["cells"] or frozen["binding"] != fresh["binding"]:
            problems.append(f"{frozen['key']}: Zellen oder Zahl der Grenzen verschieden")
        for n, value in frozen["exact"].items():
            if abs(value - fresh["exact"][n]) > 1e-6:
                problems.append(f"{frozen['key']} n={n}: exakt {value} gegen {fresh['exact'][n]}")
        for n, value in frozen.get("simulation", {}).items():
            if abs(value - fresh["simulation"][n]) > 1e-4:
                problems.append(f"{frozen['key']} n={n}: Simulation {value} gegen {fresh['simulation'][n]}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="neu rechnen und mit der Datei vergleichen")
    args = parser.parse_args()
    fresh = compute()
    worst = max(abs(case["simulation"][n] - case["exact"][n]) / standard_error(case["exact"][n])
                for case in fresh["cases"] for n in case["exact"])
    for case in fresh["cases"]:
        parts = [f"n={n}: {100 * case['exact'][n]:.4f} % | {100 * case['simulation'][n]:.4f} %" for n in case["exact"]]
        print(f"{case['key']:<14s} Grenzen={case['binding']}  " + "  ".join(parts))
    print(f"größter Abstand Simulation - exakt: {worst:.2f} Standardfehler ({REPS} Stichprobenpaare je Zelle, Zufalls-Seed {SEED})")
    if args.check:
        problems = compare(json.loads(TARGET.read_text(encoding="utf-8")), fresh)
        print("\n".join(problems) if problems else "Datei stimmt mit der Neurechnung überein.")
        return 1 if problems else 0
    TARGET.write_text(json.dumps(fresh, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"geschrieben: {TARGET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
