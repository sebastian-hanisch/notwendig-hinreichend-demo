"""Daten der Demo: Maschinentag (Modell, exakt in Brüchen) und eigene Zahlen (ganze Tage je 100).

Beide Quellen liefern dasselbe Objekt `Data` mit den Anteilen
    a = P(X=1, Y=1), b = P(X=1, Y=0), c = P(X=0, Y=1), d = P(X=0, Y=0)      (Beobachtung)
    p0 = P(Y0=1), p1 = P(Y1=1)                                                (Versuch, dieselbe Grundgesamtheit)
Das Modell legt nur die Randgesetze je Welt fest; wie derselbe Tag in beiden Welten zusammenhängt, bleibt offen."""

from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache

import nuh_constants as C


@dataclass(frozen=True, kw_only=True)
class Settings:
    source: str = C.SOURCE_MODEL
    share: int = C.DEFAULT_SHARE
    rate_calm: int = C.DEFAULT_RATE_CALM
    rate_full: int = C.DEFAULT_RATE_FULL
    down: int = C.DEFAULT_DOWN
    deadline: int = C.DEFAULT_DEADLINE
    x: int = C.DEFAULT_X
    x_late: int = C.DEFAULT_X_LATE
    nx_late: int = C.DEFAULT_NX_LATE
    exp0: int = C.DEFAULT_EXP0
    exp1: int = C.DEFAULT_EXP1
    mono: bool = False


@dataclass(frozen=True, kw_only=True)
class DayType:
    """Ein Tagestyp des Modells: Anteil an allen Tagen, Ausfallrate und die beiden Randrisiken für Auftrag 6."""

    name: str
    weight: Fraction
    rate: Fraction
    p0: Fraction
    p1: Fraction


@dataclass(frozen=True, kw_only=True)
class Data:
    a: Fraction
    b: Fraction
    c: Fraction
    d: Fraction
    p0: Fraction
    p1: Fraction
    day_types: tuple[DayType, ...] = ()      # nur im Modell

    @property
    def q(self) -> Fraction:
        """P(Y=1): Anteil der späten Tage in der Beobachtung."""
        return self.a + self.c

    @property
    def exposed(self) -> Fraction:
        """P(X=1): Anteil der Ausfalltage."""
        return self.a + self.b


def finish_distribution(arrivals, down: int) -> dict[int, Fraction]:
    """Verteilung des Fertigstellungszeitpunkts des letzten Auftrags (Vorwärtsrechnung).

    Je Auftrag i: Beginn = max(Fertigstellung davor, Ankunft) plus `down` vor Auftrag 3, Ende = Beginn + Bearbeitungsdauer."""
    dist = {0: Fraction(1)}
    for i, arrival in enumerate(arrivals):
        new: dict[int, Fraction] = {}
        for end, prob in dist.items():
            start = max(end, arrival) + (down if i == C.DOWN_INDEX else 0)
            for duration, weight in C.DURATIONS.items():
                key = start + duration
                new[key] = new.get(key, Fraction(0)) + prob * weight
        dist = new
    return dist


@lru_cache(maxsize=None)
def p_late(day: str, down: int, deadline: int) -> Fraction:
    """P(Durchlaufzeit von Auftrag 6 > Frist) an einem Tag des Typs `day` bei Stillstand `down` (0 = kein Ausfall)."""
    arrivals = C.ARRIVALS[day]
    dist = finish_distribution(arrivals, down)
    return sum((prob for end, prob in dist.items() if end - arrivals[-1] > deadline), Fraction(0))


def day_laws(down: int, deadline: int) -> dict[str, tuple[Fraction, Fraction]]:
    """Randrisiken je Tagestyp: (p0z ohne Ausfall, p1z mit Ausfall)."""
    return {day: (p_late(day, 0, deadline), p_late(day, down, deadline)) for day in (C.DAY_CALM, C.DAY_FULL)}


def model_data(share: int, rate_calm: int, rate_full: int, down: int, deadline: int) -> Data:
    """Maschinentag: Anteil voller Tage und Ausfallraten in Prozent. Innerhalb eines Tagestyps hängt der Ausfall nicht an den Dauern."""
    full = Fraction(share, 100)
    weights = {C.DAY_CALM: 1 - full, C.DAY_FULL: full}
    rates = {C.DAY_CALM: Fraction(rate_calm, 100), C.DAY_FULL: Fraction(rate_full, 100)}
    laws = day_laws(down, deadline)
    types = tuple(DayType(name=z, weight=weights[z], rate=rates[z], p0=laws[z][0], p1=laws[z][1]) for z in (C.DAY_CALM, C.DAY_FULL))
    return Data(
        a=sum(t.weight * t.rate * t.p1 for t in types),
        b=sum(t.weight * t.rate * (1 - t.p1) for t in types),
        c=sum(t.weight * (1 - t.rate) * t.p0 for t in types),
        d=sum(t.weight * (1 - t.rate) * (1 - t.p0) for t in types),
        p0=sum(t.weight * t.p0 for t in types),
        p1=sum(t.weight * t.p1 for t in types),
        day_types=types,
    )


def input_problem(x: int, x_late: int, nx_late: int, exp0: int, exp1: int) -> str | None:
    """Eigene Zahlen: mehr späte Tage als Tage der Gruppe wird gemeldet, nicht still verschoben."""
    for value in (x, x_late, nx_late, exp0, exp1):
        if not 0 <= value <= C.DAYS:
            raise ValueError(f"{value} liegt außerhalb von 0 bis {C.DAYS}")
    problems = []
    if x_late > x:
        problems.append(f"Von {x} Ausfalltagen können nicht {x_late} spät sein.")
    if nx_late > C.DAYS - x:
        problems.append(f"Von {C.DAYS - x} Tagen ohne Ausfall können nicht {nx_late} spät sein.")
    return " ".join(problems) or None


def own_data(x: int, x_late: int, nx_late: int, exp0: int, exp1: int) -> Data:
    """Eigene Zahlen in Tagen je 100. Der Versuch zählt die späten unter je 100 Tagen ohne bzw. mit Ausfall."""
    problem = input_problem(x, x_late, nx_late, exp0, exp1)
    if problem:
        raise ValueError(problem)
    day = Fraction(1, C.DAYS)
    return Data(a=x_late * day, b=(x - x_late) * day, c=nx_late * day, d=(C.DAYS - x - nx_late) * day, p0=exp0 * day, p1=exp1 * day)
