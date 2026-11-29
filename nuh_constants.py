"""Konstanten: Regler-Grenzen, feste Annahmen des Maschinentags, Farben und Presets.

Alle Modelle und Zahlen der Demo sind ausgedacht."""

from fractions import Fraction

LEITFRAGE = "Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl?"

SOURCE_MODEL, SOURCE_OWN = "modell", "eigen"
SOURCES = (SOURCE_MODEL, SOURCE_OWN)
SOURCE_LABELS = {SOURCE_MODEL: "Maschinentag (Modell)", SOURCE_OWN: "Eigene Zahlen"}

# --- Maschinentag (Modell) -------------------------------------------------------------------------------------------------------------------
DAY_CALM, DAY_FULL = "ruhig", "voll"
ARRIVALS = {DAY_CALM: (0, 2, 4, 6, 8, 10), DAY_FULL: (0, 1, 3, 4, 6, 8)}            # Ankunftszeiten der 6 Aufträge
DURATIONS = {1: Fraction(3, 10), 2: Fraction(1, 2), 3: Fraction(1, 5)}              # Bearbeitungsdauer -> Wahrscheinlichkeit
DOWN_INDEX = 2                                                                      # Stillstand vor dem dritten Auftrag (Index 2)

# Reglergrenzen. Rechenaufwand: je Tagestyp und Welt eine Vorwärtsrechnung über höchstens 6 Aufträge x 3 Dauern x wenige Dutzend Endzeiten.
SHARE_MIN, SHARE_MAX, SHARE_STEP, DEFAULT_SHARE = 10, 90, 10, 30                    # Anteil voller Tage in Prozent
RATE_MIN, RATE_MAX, RATE_STEP = 5, 95, 5                                            # Ausfallraten in Prozent
DEFAULT_RATE_CALM, DEFAULT_RATE_FULL = 10, 60
DOWN_MIN, DOWN_MAX, DEFAULT_DOWN = 1, 4, 2                                          # Länge des Stillstands in Zeiteinheiten
DEADLINE_MIN, DEADLINE_MAX, DEFAULT_DEADLINE = 2, 5, 3                              # Frist für die Durchlaufzeit von Auftrag 6

# Eigene Zahlen: ganze Tage je 100. Voreinstellung ist "Hundert Tage".
DAYS = 100
OWN_MIN, OWN_MAX = 0, 100
DEFAULT_X, DEFAULT_X_LATE, DEFAULT_NX_LATE, DEFAULT_EXP0, DEFAULT_EXP1 = 20, 15, 20, 30, 60

HALF = Fraction(1, 2)
KNAPP = Fraction(1, 100)        # "knapp": eine PN-Schranke liegt höchstens so weit von 1/2

# Beispiel mit Tagestyp für die hundert Tage: je Typ (Ausfall spät, Ausfall pünktlich, ohne Ausfall spät, ohne Ausfall pünktlich,
# späte Tage im Versuch ohne Ausfall, mit Ausfall), Versuchszahlen bezogen auf alle Tage des Typs.
HUNDRED_BY_TYPE = {DAY_FULL: (11, 1, 16, 12, 25, 30), DAY_CALM: (4, 4, 4, 48, 5, 30)}

# --- Farben ----------------------------------------------------------------------------------------------------------------------------------
COLOR_MAIN = "#2F6B65"
COLOR_WRONG = "#b85c38"
COLOR_OTHER = "#7a6fb0"
COLOR_GREY = "#8a8f98"
COLOR_HALF = "#c0392b"
# Kartentypen der Ausfalltage: (spät ohne Ausfall, spät mit Ausfall) -> (Farbe, Zeichen, Name)
CARD_BOTH = ("#8c6bb1", "●", "spät mit und ohne Ausfall")
CARD_NEEDED = ("#2F6B65", "▲", "nur mit Ausfall spät (notwendig)")
CARD_HELPED = ("#d08030", "▼", "nur ohne Ausfall spät (Ausfall macht pünktlich)")
CARD_NEVER = ("#b9bec6", "○", "mit und ohne Ausfall pünktlich")

# --- Presets ---------------------------------------------------------------------------------------------------------------------------------


def _model(share=DEFAULT_SHARE, rate_calm=DEFAULT_RATE_CALM, rate_full=DEFAULT_RATE_FULL, down=DEFAULT_DOWN, deadline=DEFAULT_DEADLINE):
    return {"source": SOURCE_MODEL, "share": share, "rate_calm": rate_calm, "rate_full": rate_full, "down": down, "deadline": deadline,
            "mono": False}


def _own(x, x_late, nx_late, exp0, exp1, mono=False):
    return {"source": SOURCE_OWN, "x": x, "x_late": x_late, "nx_late": nx_late, "exp0": exp0, "exp1": exp1, "mono": mono}


PRESETS = {
    "Maschinentag (Voreinstellung)": _model(),
    "Gleiche Ausfallraten": _model(rate_calm=30, rate_full=30),
    "Kurze Frist": _model(deadline=2),
    "Hundert Tage": _own(20, 15, 20, 30, 60),
    "Am Rand: PN = 1": _own(20, 15, 20, 20, 60),
    "Monotonie widerlegt": _own(20, 15, 20, 38, 60, mono=True),
    "Versuchs-RR 2,5, PN höchstens 0,4": _own(20, 15, 4, 18, 45),
    "Der Versuch engt nichts ein": _own(20, 5, 20, 30, 40),
}
PRESET_HELP = {
    "Maschinentag (Voreinstellung)": "Modell: 30 % volle Tage, Ausfallrate 10 % (ruhig) und 60 % (voll), Stillstand 2, Frist 3. "
                                     "Die untere PN-Schranke liegt knapp über 1/2.",
    "Gleiche Ausfallraten": "Ausfallrate an beiden Tagestypen 30 %: Die Fehlrechnung mit der Beobachtung trifft hier das richtige Intervall.",
    "Kurze Frist": "Frist 2 statt 3: Die richtige Rechnung sagt höchstens die Hälfte, die Fehlrechnung bleibt offen.",
    "Hundert Tage": "Eigene Zahlen, von Hand nachrechenbar: PN liegt zwischen 1/3 und 2/3.",
    "Am Rand: PN = 1": "Nur eine Zahl anders als bei den hundert Tagen: spät im Versuch ohne Ausfall 20 statt 30. PN wird ein Punkt.",
    "Monotonie widerlegt": "Spät im Versuch ohne Ausfall 38, Kästchen zur Annahme gesetzt: Die Zahlen widerlegen die Annahme.",
    "Versuchs-RR 2,5, PN höchstens 0,4": "Das Risikoverhältnis des Versuchs liegt über 2, PN aber bei höchstens 0,4.",
    "Der Versuch engt nichts ein": "Beobachtung und Versuch zusammen lassen PN bei [0; 1].",
}
