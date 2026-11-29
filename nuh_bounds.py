"""Schranken und Kennzahlen, alles exakt in Brüchen.

PN = P(Y0=0 | X=1, Y=1) (Wahrscheinlichkeit der Notwendigkeit), PS = P(Y1=1 | X=0, Y=0) (des Hinreichens), PNS = P(Y0=0, Y1=1).
Die Schranken für Beobachtung plus Versuch folgen Tian und Pearl (2000); p1 kommt in der PN-Schranke nicht vor."""

from fractions import Fraction

import nuh_constants as C
from nuh_scenario import Data, DayType

ZERO, ONE = Fraction(0), Fraction(1)

JA, NEIN, OFFEN = "ja", "nein", "offen"


def admissible_p0(data: Data) -> tuple[Fraction, Fraction]:
    """Werte von p0, die zur Beobachtung passen: c <= p0 <= 1 - d."""
    return data.c, 1 - data.d


def admissible_p1(data: Data) -> tuple[Fraction, Fraction]:
    """Werte von p1, die zur Beobachtung passen: a <= p1 <= 1 - b."""
    return data.a, 1 - data.b


def compatible(data: Data) -> bool:
    """Gibt es eine gemeinsame Typentabelle (ohne weitere Annahme), die Beobachtung und Versuch erzeugt?"""
    lo0, hi0 = admissible_p0(data)
    lo1, hi1 = admissible_p1(data)
    return lo0 <= data.p0 <= hi0 and lo1 <= data.p1 <= hi1


def r0_exposed(data: Data) -> Fraction:
    """P(Y0=1 | X=1): Anteil der Ausfalltage, die auch ohne Ausfall spät wären. Folgt erst aus Beobachtung UND Versuch."""
    return (data.p0 - data.c) / data.exposed


def r1_exposed(data: Data) -> Fraction:
    """P(Y=1 | X=1)."""
    return data.a / data.exposed


def exo_bounds(r1: Fraction, r0: Fraction) -> tuple[Fraction, Fraction]:
    """PN-Schranken, wenn die Ursache exogen ist (r1 = Risiko mit, r0 = Risiko ohne), r1 > 0."""
    return max(ZERO, r1 - r0) / r1, min(r1, 1 - r0) / r1


def pn_bounds(data: Data) -> tuple[Fraction, Fraction]:
    """PN bei Beobachtung plus Versuch (a > 0, verträgliche Daten)."""
    return max(ZERO, (data.q - data.p0) / data.a), min(ONE, (1 - data.p0 - data.d) / data.a)


def ps_bounds(data: Data) -> tuple[Fraction, Fraction] | None:
    """PS; ohne pünktliche Tage ohne Ausfall (d = 0) nicht definiert."""
    if data.d == 0:
        return None
    return max(ZERO, (data.p1 - data.q) / data.d), min(ONE, (data.p1 - data.a) / data.d)


def pns_bounds(data: Data) -> tuple[Fraction, Fraction]:
    a, b, c, d, p0, p1, q = data.a, data.b, data.c, data.d, data.p0, data.p1, data.q
    return max(ZERO, p1 - p0, q - p0, p1 - q), min(p1, 1 - p0, a + d, p1 - p0 + b + c)


def experiment_only_bounds(data: Data) -> tuple[Fraction, Fraction]:
    """Nur der Versuch, über die Beobachtungstage nichts bekannt, keine Zusatzannahme, p1 > 0."""
    if data.p0 == 0:
        return ONE, ONE
    if data.p0 == 1:
        return ZERO, ZERO
    return ZERO, ONE


def naive_bounds(data: Data) -> tuple[Fraction, Fraction] | None:
    """FEHLRECHNUNG: die Tage ohne Ausfall als Vergleich nehmen, als wäre der Ausfall zufällig. None ohne Tage ohne Ausfall."""
    if data.c + data.d == 0:
        return None
    return exo_bounds(r1_exposed(data), data.c / (data.c + data.d))


def trial_case_bounds(data: Data) -> tuple[Fraction, Fraction]:
    """Anderer Fall: ein verspäteter Tag aus dem Versuch, dessen Ausfall zugeteilt wurde (p1 > 0)."""
    return exo_bounds(data.p1, data.p0)


def judgement(bounds: tuple[Fraction, Fraction]) -> str:
    """Rechenschwelle 1/2: 'ja', wenn die untere Schranke darüber liegt; 'nein', wenn die obere höchstens 1/2 ist; sonst 'offen'."""
    lo, hi = bounds
    if lo > C.HALF:
        return JA
    if hi <= C.HALF:
        return NEIN
    return OFFEN


def near_half(bounds: tuple[Fraction, Fraction]) -> tuple[str, Fraction] | None:
    """'knapp': die nächstliegende Schranke ist höchstens 0,01 von 1/2 entfernt -> ('untere' | 'obere', Abstand), sonst None."""
    lo, hi = bounds
    dl, dh = abs(lo - C.HALF), abs(hi - C.HALF)
    side, dist = ("untere", dl) if dl <= dh else ("obere", dh)
    return (side, dist) if dist <= C.KNAPP else None


def point_kind(data: Data) -> str | None:
    """Ist das PN-Intervall ein Punkt? 'rand' (r0 ist 0 oder 1: p0 auf der Verträglichkeitsgrenze) oder 'alle_spaet' (r1 = 1)."""
    lo, hi = pn_bounds(data)
    if lo != hi:
        return None
    return "rand" if r0_exposed(data) in (0, 1) else "alle_spaet"


# --- Monotonie -------------------------------------------------------------------------------------------------------------------------------


def forced_helped(data: Data) -> tuple[Fraction, Fraction]:
    """Mindestanteil (an allen Tagen), an denen der Ausfall pünktlich macht (Y0=1, Y1=0): (unter den Ausfalltagen, unter den übrigen)."""
    return max(ZERO, data.p0 - data.q), max(ZERO, data.q - data.p1)


def max_helped(data: Data) -> tuple[Fraction, Fraction]:
    """Größtmöglicher Anteil solcher Tage je Gruppe über alle verträglichen Typentabellen."""
    return min(data.b, data.p0 - data.c), min(data.c, 1 - data.b - data.p1)


def monotone_compatible(data: Data) -> bool:
    """Passt die Annahme 'der Ausfall macht keinen Tag pünktlich' zu den Zahlen?"""
    return compatible(data) and data.p0 <= data.q <= data.p1


def monotone_status(data: Data) -> str:
    """'widerlegt', 'erzwungen' (keine verträgliche Tabelle enthält einen solchen Tag) oder 'offen' (verträglich, nicht bewiesen)."""
    if forced_helped(data) != (0, 0):
        return "widerlegt"
    return "erzwungen" if sum(max_helped(data)) == 0 else "offen"


def monotone_pn(data: Data) -> Fraction:
    """PN unter Monotonie (nur sinnvoll, wenn die Annahme mit den Zahlen verträglich ist)."""
    return (data.q - data.p0) / data.a


# --- Risikoverhältnisse ----------------------------------------------------------------------------------------------------------------------

UNBOUNDED, UNDEFINED = "unbegrenzt", "nicht definiert"


def _ratio(numerator: Fraction, denominator: Fraction):
    return UNBOUNDED if denominator == 0 else numerator / denominator


def risk_ratios(data: Data) -> dict:
    """Drei Risikoverhältnisse: Beobachtung, Versuch, Ausfalltage (r1/r0). Wert: Bruch, 'unbegrenzt' oder 'nicht definiert' (a > 0)."""
    unexposed = data.c + data.d
    observation = UNDEFINED if unexposed == 0 else _ratio(r1_exposed(data), data.c / unexposed)
    return {"beobachtung": observation, "versuch": _ratio(data.p1, data.p0), "ausfalltage": _ratio(r1_exposed(data), r0_exposed(data))}


def over_two(ratio) -> bool:
    """'unbegrenzt' zählt als über 2; 'nicht definiert' nicht."""
    if ratio == UNBOUNDED:
        return True
    return ratio != UNDEFINED and ratio > 2


# --- Tagestyp --------------------------------------------------------------------------------------------------------------------------------


def day_type_bounds(day: DayType) -> tuple[Fraction, Fraction]:
    """PN für einen Fall, dessen Tagestyp bekannt ist. Im Modell hängt der Ausfall innerhalb eines Typs nicht an den Dauern."""
    return exo_bounds(day.p1, day.p0)


def weighted_bounds(parts) -> tuple[Fraction, Fraction]:
    """Tagestyp bekannt in den Daten, aber nicht für den Fall: je Schicht rechnen und nach der Verteilung des Falls gewichten.

    `parts`: Folge von (Gewicht des Typs unter den verspäteten Ausfalltagen, (untere, obere))."""
    parts = tuple(parts)
    return sum((w * iv[0] for w, iv in parts), ZERO), sum((w * iv[1] for w, iv in parts), ZERO)


def stratified_bounds(data: Data) -> tuple[Fraction, Fraction]:
    """Maschinentag: PN, wenn Beobachtung und Versuch je Tagestyp vorliegen, der Typ des Falls aber unbekannt ist."""
    return weighted_bounds((t.weight * t.rate * t.p1 / data.a, day_type_bounds(t)) for t in data.day_types)


def stratum_data(counts: tuple[int, int, int, int, int, int]) -> Data:
    """Eine Schicht aus ganzen Tagen (n11, n10, n01, n00, e0, e1); die Versuchszahlen beziehen sich auf alle Tage der Schicht."""
    n11, n10, n01, n00, e0, e1 = counts
    n = n11 + n10 + n01 + n00
    return Data(a=Fraction(n11, n), b=Fraction(n10, n), c=Fraction(n01, n), d=Fraction(n00, n), p0=Fraction(e0, n), p1=Fraction(e1, n))


def counted_strata_bounds(strata) -> tuple[Fraction, Fraction]:
    """Wie `stratified_bounds`, aber aus ganzen Tagen je Schicht: Beobachtung und Versuch je Schicht, Exogenität je Schicht NICHT vorausgesetzt."""
    strata = tuple(strata)
    late_exposed = sum(s[0] for s in strata)
    return weighted_bounds((Fraction(s[0], late_exposed), pn_bounds(stratum_data(s))) for s in strata if s[0])
