"""Zweiter Rechenweg für die Tests: ganzzahlige Typentabellen aufzählen. Benutzt keine Formel und keine Regel der Demo.

Eine Typentabelle verteilt N Tage auf die acht Zellen (x, y0, y1). Beobachtet wird (x, y_x); der Versuch zählt die Tage mit y0 = 1
(ohne Ausfall spät) und mit y1 = 1 (mit Ausfall spät), jeweils unter allen N Tagen."""

import itertools
from collections import defaultdict
from fractions import Fraction

CELLS = tuple(itertools.product((0, 1), repeat=3))      # (x, y0, y1)
HALF = Fraction(1, 2)


def compositions(total: int, parts: int):
    if parts == 1:
        yield (total,)
        return
    for first in range(total + 1):
        for rest in compositions(total - first, parts - 1):
            yield (first, *rest)


def six_of(table: dict) -> tuple:
    """(n11, n10, n01, n00, e0, e1) einer ganzzahligen Tabelle."""
    obs = {(x, y): 0 for x in (0, 1) for y in (0, 1)}
    e0 = e1 = 0
    for (x, y0, y1), n in table.items():
        obs[(x, y1 if x else y0)] += n
        e0 += n * y0
        e1 += n * y1
    return obs[(1, 1)], obs[(1, 0)], obs[(0, 1)], obs[(0, 0)], e0, e1


def all_tables_by_data(days: int) -> dict:
    """Alle Typentabellen mit `days` Tagen, nach ihren sechs Datenzahlen gruppiert."""
    grouped = defaultdict(list)
    for counts in compositions(days, len(CELLS)):
        table = dict(zip(CELLS, counts))
        grouped[six_of(table)].append(table)
    return grouped


def brute_tables(n11, n10, n01, n00, e0, e1):
    """Schnellere Aufzählung für 100 Tage: je Zelle der Beobachtung die Zahl der Tage mit dem unbeobachteten Ausgang = 1."""
    total = n11 + n10 + n01 + n00
    for k_late in range(n11 + 1):                 # Ausfalltage, spät, auch ohne Ausfall spät
        k_ontime = e0 - n01 - k_late              # Ausfalltage, pünktlich, ohne Ausfall spät
        if not 0 <= k_ontime <= n10:
            continue
        for j_late in range(n01 + 1):             # ohne Ausfall, spät, auch mit Ausfall spät
            j_ontime = e1 - n11 - j_late          # ohne Ausfall, pünktlich, mit Ausfall spät
            if not 0 <= j_ontime <= n00:
                continue
            table = {
                (1, 1, 1): k_late, (1, 0, 1): n11 - k_late, (1, 1, 0): k_ontime, (1, 0, 0): n10 - k_ontime,
                (0, 1, 1): j_late, (0, 1, 0): n01 - j_late, (0, 0, 1): j_ontime, (0, 0, 0): n00 - j_ontime,
            }
            assert sum(table.values()) == total
            yield table


def pn(table) -> Fraction:
    return Fraction(table[(1, 0, 1)], table[(1, 0, 1)] + table[(1, 1, 1)])


def ps(table) -> Fraction:
    return Fraction(table[(0, 0, 1)], table[(0, 0, 1)] + table[(0, 0, 0)])


def pns(table) -> Fraction:
    return Fraction(table[(0, 0, 1)] + table[(1, 0, 1)], sum(table.values()))


def helped(table) -> tuple[int, int]:
    """Tage, an denen der Ausfall pünktlich macht (y0 = 1, y1 = 0): (Ausfalltage, übrige)."""
    return table[(1, 1, 0)], table[(0, 1, 0)]


def overlap(table) -> int:
    """Ausfalltage, die mit und ohne Ausfall spät sind."""
    return table[(1, 1, 1)]


def value_range(tables, measure):
    values = [measure(t) for t in tables]
    return min(values), max(values)
