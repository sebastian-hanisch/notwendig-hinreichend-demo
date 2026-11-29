"""Typentabellen: Jeder Tag hat die zwei potentiellen Ausgänge (Y0, Y1) und die beobachtete Ursache X.

Eine Tabelle ist ein Wörterbuch (x, y0, y1) -> Anteil an allen Tagen. Für die Ausfalltage ist genau eine Zahl frei: der Anteil der Tage,
die mit UND ohne Ausfall spät sind (Überschneidung k). Alles Übrige bei den Ausfalltagen folgt aus den Datenzahlen."""

from fractions import Fraction

from nuh_bounds import r0_exposed
from nuh_scenario import Data

ZERO = Fraction(0)
EXPOSED_TYPES = ((1, 1), (0, 1), (1, 0), (0, 0))   # (y0, y1): beide spät, nur mit, nur ohne, nie


def overlap_range(data: Data) -> tuple[Fraction, Fraction]:
    """Kleinste und größte Überschneidung (Anteil an allen Tagen) zwischen 'spät mit' (a) und 'spät ohne' unter den Ausfalltagen."""
    late_without = r0_exposed(data) * data.exposed
    return max(ZERO, data.a + late_without - data.exposed), min(data.a, late_without)


def type_table(data: Data, overlap: Fraction) -> dict:
    """Vollständige Typentabelle mit der Überschneidung `overlap` bei den Ausfalltagen.

    Die Tage ohne Ausfall bekommen die Aufteilung mit möglichst vielen 'immer spät', also mit der kleinsten erlaubten Zahl an Tagen,
    an denen der Ausfall pünktlich macht."""
    low, high = overlap_range(data)
    if not low <= overlap <= high:
        raise ValueError("Überschneidung außerhalb des erlaubten Bereichs")
    late_without = r0_exposed(data) * data.exposed
    unexposed_late_with = data.p1 - data.a                       # Tage ohne Ausfall, die mit Ausfall spät wären
    both_unexposed = min(data.c, unexposed_late_with)
    return {
        (1, 1, 1): overlap,
        (1, 0, 1): data.a - overlap,
        (1, 1, 0): late_without - overlap,
        (1, 0, 0): data.exposed - data.a - late_without + overlap,
        (0, 1, 1): both_unexposed,
        (0, 1, 0): data.c - both_unexposed,
        (0, 0, 1): unexposed_late_with - both_unexposed,
        (0, 0, 0): data.d - unexposed_late_with + both_unexposed,
    }


def six_numbers(table: dict) -> dict:
    """Die sechs Datenzahlen, die eine Typentabelle erzeugt (vier Beobachtungszellen, zwei Versuchszahlen)."""
    observed = {(x, y): ZERO for x in (0, 1) for y in (0, 1)}
    p0 = p1 = ZERO
    for (x, y0, y1), share in table.items():
        observed[(x, y1 if x else y0)] += share
        p0 += share * y0
        p1 += share * y1
    return {"a": observed[(1, 1)], "b": observed[(1, 0)], "c": observed[(0, 1)], "d": observed[(0, 0)], "p0": p0, "p1": p1}


def pn_of(table: dict) -> Fraction:
    """PN in dieser Tabelle: unter den verspäteten Ausfalltagen der Anteil mit Y0 = 0."""
    return table[(1, 0, 1)] / (table[(1, 0, 1)] + table[(1, 1, 1)])


def exposed_shares(table: dict) -> tuple[Fraction, ...]:
    """Anteile der vier Typen unter den Ausfalltagen, in der Reihenfolge EXPOSED_TYPES."""
    total = sum(table[(1, y0, y1)] for y0, y1 in EXPOSED_TYPES)
    return tuple(table[(1, y0, y1)] / total for y0, y1 in EXPOSED_TYPES)


def helped_by_group(table: dict) -> tuple[Fraction, Fraction]:
    """Anteil (an allen Tagen), an denen der Ausfall pünktlich macht: (Ausfalltage, Tage ohne Ausfall)."""
    return table[(1, 1, 0)], table[(0, 1, 0)]


def card_counts(shares, cards: int) -> tuple[int, ...]:
    """Anteile auf `cards` Karten verteilen (größte Reste zuerst); die Summe ist genau `cards`."""
    exact = [share * cards for share in shares]
    counts = [int(value) for value in exact]
    order = sorted(range(len(exact)), key=lambda i: (-(exact[i] - counts[i]), i))
    for i in order[: cards - sum(counts)]:
        counts[i] += 1
    return tuple(counts)
