"""Anzeigeformate mit Dezimalkomma. Angezeigte untere Schranken werden abgerundet, obere aufgerundet, Punkte kaufmännisch gerundet;
Vergleiche rechnen in Brüchen."""

import math
from fractions import Fraction

import nuh_bounds as B
import nuh_constants as C

MAX_DIGITS = 12


def _scaled_text(number: int, digits: int) -> str:
    sign = "-" if number < 0 else ""
    whole, rest = divmod(abs(number), 10 ** digits)
    return f"{sign}{whole},{rest:0{digits}d}" if digits else f"{sign}{whole}"


def _fmt(value: Fraction, digits: int, rounder) -> str:
    """Formatiert exakt; 0 und 1 ohne Nachkommastellen. Zeigt die gerundete Zahl 1/2, 0 oder 1, obwohl der Wert davon abweicht,
    werden weitere Stellen gezeigt."""
    value = Fraction(value)
    if value in (0, 1):
        return str(int(value))
    while True:
        number = rounder(value * 10 ** digits)
        shown = Fraction(number, 10 ** digits)
        if digits >= MAX_DIGITS or shown == value or shown not in (0, C.HALF, 1):
            return _scaled_text(number, digits)
        digits += 1


def dec(value, digits: int = 3) -> str:
    """Kaufmännisch gerundete Anzeige für Punktwerte."""
    return _fmt(value, digits, round)


def dec_down(value, digits: int = 3) -> str:
    return _fmt(value, digits, math.floor)


def dec_up(value, digits: int = 3) -> str:
    return _fmt(value, digits, math.ceil)


def digits_for(bounds) -> int:
    """Vier Nachkommastellen, wenn eine Schranke höchstens 0,01 von 1/2 entfernt ist, sonst drei."""
    return 4 if B.near_half(bounds) else 3


def is_exact(value, shown: str) -> bool:
    """Gibt die angezeigte Zahl den Wert ohne Rundung wieder?"""
    return Fraction(shown.replace(",", ".")) == value


def bound_texts(bounds, digits: int | None = None) -> tuple[str, str]:
    """Anzeige von unterer und oberer Schranke. Echtes Intervall: nach außen gerundet. Punkt: zweimal derselbe kaufmännisch gerundete
    Wert, mit '≈', wenn die Stellen ihn nur gerundet wiedergeben."""
    digits = digits_for(bounds) if digits is None else digits
    if bounds[0] == bounds[1]:
        shown = dec(bounds[0], digits)
        text = shown if is_exact(bounds[0], shown) else f"≈ {shown}"
        return text, text
    return dec_down(bounds[0], digits), dec_up(bounds[1], digits)


def interval(bounds, digits: int | None = None) -> str:
    """'[unten; oben]', nach außen gerundet. Ein Punkt, der sich nur gerundet schreiben lässt, erscheint als '≈ Wert', nicht als
    Intervall."""
    lower, upper = bound_texts(bounds, digits)
    if lower.startswith("≈"):
        return lower
    return f"[{lower}; {upper}]"


def interval_pair(first, second) -> tuple[str, str]:
    """Zwei verschiedene Intervalle so formatieren, dass auch ihre Anzeige verschieden ist."""
    digits = max(digits_for(first), digits_for(second))
    while digits < MAX_DIGITS and first != second and interval(first, digits) == interval(second, digits):
        digits += 1
    return interval(first, digits), interval(second, digits)


def fraction_text(value, max_denominator: int = 200) -> str | None:
    """'1/3', wenn der Nenner klein genug ist, sonst None."""
    value = Fraction(value)
    if value.denominator > max_denominator:
        return None
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def interval_fraction(bounds) -> str | None:
    """'[1/3; 2/3]', bei einem Punkt nur der Bruch; None, wenn ein Nenner zu groß ist."""
    lo, hi = fraction_text(bounds[0]), fraction_text(bounds[1])
    if lo is None or hi is None:
        return None
    return lo if bounds[0] == bounds[1] else f"[{lo}; {hi}]"


def percent(value, digits: int = 1) -> str:
    """Anteil als Prozentzahl ohne Prozentzeichen; ein positiver Anteil wird nie als 0 gezeigt."""
    value = Fraction(value) * 100
    while digits < MAX_DIGITS and value != 0 and round(value * 10 ** digits) == 0:
        digits += 1
    return _scaled_text(round(value * 10 ** digits), digits)


def percent_down(value, digits: int = 1) -> str:
    """Abgerundete Prozentzahl (für 'mindestens'); über der Hälfte bleibt die Anzeige über 50, ein positiver Anteil über 0."""
    return _percent_directed(value, digits, math.floor)


def percent_up(value, digits: int = 1) -> str:
    """Aufgerundete Prozentzahl (für 'höchstens')."""
    return _percent_directed(value, digits, math.ceil)


def _percent_directed(value, digits: int, rounder) -> str:
    exact = Fraction(value) * 100
    while True:
        number = rounder(exact * 10 ** digits)
        shown = Fraction(number, 10 ** digits)
        if digits >= MAX_DIGITS or shown == exact or shown not in (0, 50, 100):
            return _scaled_text(number, digits)
        digits += 1


def days(value) -> str:
    """Anteil als Zahl der Tage je 100 (eigene Zahlen: ganze Tage)."""
    value = Fraction(value) * C.DAYS
    return str(value.numerator) if value.denominator == 1 else dec(value, 2)


def ratio(value) -> str:
    """Risikoverhältnis mit zwei Nachkommastellen; ein Wert ungleich 2 wird nie als '2,00' gezeigt."""
    if value in (B.UNBOUNDED, B.UNDEFINED):
        return value
    digits = 2
    while digits < MAX_DIGITS and value != 2 and round(value * 10 ** digits) == 2 * 10 ** digits:
        digits += 1
    return _scaled_text(round(Fraction(value) * 10 ** digits), digits)
