"""Auswertung und Verdikte. Jedes Verdikt ist eine reine Funktion (Art, Text); die App ruft nur `st.<Art>(Text)`."""

from dataclasses import dataclass, replace
from fractions import Fraction

import nuh_bounds as B
import nuh_constants as C
import nuh_format as F
import nuh_scenario as S
import nuh_tables as T

INPUT_ERROR, CONTRADICTION, UNDEFINED, OK = "eingabe", "widerspruch", "undefiniert", "ok"

JUDGEMENT_WORDS = {B.JA: "mehr als die Hälfte", B.NEIN: "höchstens die Hälfte", B.OFFEN: "offen"}
DAY_CHOICES = ("unbekannt", C.DAY_CALM, C.DAY_FULL)
DAY_ADJECTIVE = {C.DAY_CALM: "ruhigen", C.DAY_FULL: "vollen"}
SAMPLE_POINTER_PAGE = "unten, „Wo die Annahmen enden“"
SAMPLE_POINTER_REPORT = "in der App im Abschnitt „Wo die Annahmen enden“"


@dataclass(frozen=True)
class Analysis:
    settings: S.Settings
    status: str
    data: S.Data | None = None
    problem: str | None = None

    @property
    def bounds(self) -> tuple[Fraction, Fraction]:
        """PN-Intervall aus Beobachtung plus Versuch (nur Status 'ok')."""
        return B.pn_bounds(self.data)

    @property
    def is_model(self) -> bool:
        return self.settings.source == C.SOURCE_MODEL


def analyse(settings: S.Settings) -> Analysis:
    if settings.source == C.SOURCE_MODEL:
        data = S.model_data(settings.share, settings.rate_calm, settings.rate_full, settings.down, settings.deadline)
    elif settings.source == C.SOURCE_OWN:
        own = (settings.x, settings.x_late, settings.nx_late, settings.exp0, settings.exp1)
        problem = S.input_problem(*own)
        if problem:
            return Analysis(settings, INPUT_ERROR, None, problem)
        data = S.own_data(*own)
    else:
        raise ValueError(f"unbekannte Datenquelle {settings.source!r}")
    if not B.compatible(data):
        return Analysis(settings, CONTRADICTION, data)
    if data.a == 0:
        return Analysis(settings, UNDEFINED, data)
    return Analysis(settings, OK, data)


# --- Rang 1 und 2 (und die unpassende Eingabe): nur dieser Satz ----------------------------------------------------------------------------


def verdict_blocked(an: Analysis) -> tuple[str, str] | None:
    """Der eine Satz, wenn PN nicht berechnet wird; None, wenn gerechnet werden kann."""
    if an.status == OK:
        return None
    if an.status == INPUT_ERROR:
        return "warning", f"Die Eingabe passt nicht zusammen. {an.problem} PN wird nicht berechnet."
    if an.status == CONTRADICTION:
        lo0, hi0 = B.admissible_p0(an.data)
        lo1, hi1 = B.admissible_p1(an.data)
        return "warning", ("Keine Typentabelle erzeugt Beobachtung und Versuch zugleich. PN wird nicht berechnet. Zu dieser Beobachtung passen "
                           f"im Versuch von je 100 Tagen ohne Ausfall {F.days(lo0)} bis {F.days(hi0)} späte und mit Ausfall "
                           f"{F.days(lo1)} bis {F.days(hi1)} späte.")
    return "warning", "Es gibt keinen verspäteten Ausfalltag. PN ist nicht definiert."


# --- Hauptverdikt ----------------------------------------------------------------------------------------------------------------------------


def main_case(an: Analysis) -> str:
    """Rangfolge der Hauptverdikte: genau ein Fall je Eingabe."""
    if an.status != OK:
        return an.status
    lo, hi = an.bounds
    kind = B.point_kind(an.data)
    if kind:
        return "punkt_" + kind
    if (lo, hi) == (0, 1):
        return "ohne_wirkung"
    return B.judgement((lo, hi))


def verdict_main(an: Analysis, sample_pointer: str = SAMPLE_POINTER_PAGE) -> tuple[str, str]:
    """`sample_pointer`: wo der Abschnitt zu den Stichproben steht (der PDF-Bericht hat ihn nicht)."""
    blocked = verdict_blocked(an)
    if blocked:
        return blocked
    case = main_case(an)
    lo, hi = an.bounds
    digits = F.digits_for((lo, hi))
    if case.startswith("punkt_"):
        half = "mehr als die Hälfte" if lo > C.HALF else "nicht mehr als die Hälfte"
        sign, value = _sign_value(lo, digits)
        if case == "punkt_rand":
            return "success", (f"**PN {sign} {value}**, also {half}. Der Versuchswert ohne Ausfall liegt auf der Grenze dessen, was zur "
                               f"Beobachtung passt. Was Stichproben dort tun, hängt vom Fall ab ({sample_pointer}).")
        return "success", f"Weil jeder Ausfalltag spät war, ist **PN = 1 − r0 {sign} {value}**, also {half}."
    if case == "ohne_wirkung":
        return "info", "**Der Versuch engt hier nichts ein:** Das Intervall bleibt [0; 1]."
    percent_digits = 2 if digits == 4 else 1
    if case == B.JA:
        return "success", (f"Von den verspäteten Ausfalltagen wären **mindestens {F.percent_down(lo, percent_digits)} %** ohne Ausfall "
                           "pünktlich gewesen, also mehr als die Hälfte.")
    if case == B.NEIN:
        return "success", (f"Von den verspäteten Ausfalltagen wären **höchstens {F.percent_up(hi, percent_digits)} %** ohne Ausfall "
                           "pünktlich gewesen, also nicht mehr als die Hälfte.")
    text = ("**Offen:** „Mehr als die Hälfte“ und „höchstens die Hälfte“ sind beide mit diesen Daten verträglich "
            f"(PN in {F.interval((lo, hi))}).")
    if lo == C.HALF:
        text += " Weniger als die Hälfte ist ausgeschlossen."
    return "info", text


def _sign_value(value: Fraction, digits: int = 3) -> tuple[str, str]:
    """('=' oder '≈', kaufmännisch gerundete Zahl) für einen Punktwert."""
    shown = F.dec(value, digits)
    return "=" if F.is_exact(value, shown) else "≈", shown


def knapp_note(bounds) -> str | None:
    """Der Satz zu 'knapp' nennt, welche Schranke wie weit von 1/2 liegt."""
    near = B.near_half(bounds)
    if not near:
        return None
    side, distance = near
    subject = "PN" if bounds[0] == bounds[1] else f"Die {side} Schranke"
    if distance == 0:
        return f"**Knapp:** {subject} liegt genau auf 1/2."
    return f"**Knapp:** {subject} liegt nur {F.dec(distance, 4)} von 1/2 entfernt."


def judgement_label(an: Analysis) -> str:
    """Kurzform für Kennzahl und PDF."""
    word = JUDGEMENT_WORDS[B.judgement(an.bounds)]
    return f"{word} (knapp)" if B.near_half(an.bounds) else word


# --- Experiment 1: Informationsstände ------------------------------------------------------------------------------------------------------


def state_rows(an: Analysis) -> list[dict]:
    """Die Intervallbalken aus Experiment 1. Das Monotonie-Kästchen wirkt nur auf die Zeile 'Beobachtung und Versuch'."""
    data = an.data
    both_label, both, both_note = "Beobachtung und Versuch", an.bounds, None
    if an.settings.mono:
        both_label = "Beobachtung und Versuch, mit Annahme"
        if B.monotone_status(data) == "widerlegt":
            both, both_note = None, "Annahme widerlegt, kein Intervall"
        else:
            both = (B.monotone_pn(data), B.monotone_pn(data))
    naive = B.naive_bounds(data)
    return [
        {"key": "beobachtung", "label": "nur Beobachtung", "bounds": (Fraction(0), Fraction(1)), "note": None, "style": "neutral"},
        {"key": "versuch", "label": "nur Versuch", "bounds": B.experiment_only_bounds(data), "note": None, "style": "neutral"},
        {"key": "naiv", "label": "Fehlrechnung: Beobachtung wie ein Zufallsversuch", "bounds": naive,
         "note": None if naive else "nicht berechenbar: keine Tage ohne Ausfall", "style": "wrong"},
        {"key": "beide", "label": both_label, "bounds": both, "note": both_note, "style": "main"},
        {"key": "anderer", "label": "anderer Fall: aus dem Versuch", "bounds": B.trial_case_bounds(data), "note": None, "style": "other",
         "gap": True},
    ]


def naive_relation(true_bounds, naive_bounds) -> str:
    if naive_bounds == true_bounds:
        return "gleich"
    if naive_bounds[0] > true_bounds[1] or naive_bounds[1] < true_bounds[0]:
        return "liegt ganz daneben"
    return "überlappt"


def verdict_naive(an: Analysis) -> tuple[str, str] | None:
    if an.status != OK:
        return None
    naive = B.naive_bounds(an.data)
    if naive is None:
        return "info", "Die Fehlrechnung ist nicht berechenbar: keine Tage ohne Ausfall."
    relation = naive_relation(an.bounds, naive)
    right, wrong = B.judgement(an.bounds), B.judgement(naive)
    if right == wrong:
        verdict = f"Urteil gleich (beide: {JUDGEMENT_WORDS[right]})"
    else:
        verdict = f"Urteil anders (Fehlrechnung: {JUDGEMENT_WORDS[wrong]}, richtig: {JUDGEMENT_WORDS[right]})"
    if relation == "gleich":
        reason = ""
        if an.is_model and an.settings.rate_calm == an.settings.rate_full:
            reason = " Im Modell liegt das daran, dass beide Ausfallraten gleich sind: Dann hängt der Ausfall nicht am Tagestyp."
        return "info", f"Die Fehlrechnung ist hier **gleich** der richtigen Rechnung, {F.interval(naive)}; {verdict}.{reason}"
    right_text, wrong_text = F.interval_pair(an.bounds, naive)
    target = f"dem richtigen Ergebnis PN {right_text}" if right_text.startswith("≈") else f"dem richtigen Intervall {right_text}"
    if relation == "überlappt":
        joint = f"Sie **überlappt** mit {target}"
    else:
        joint = f"Sie **liegt ganz daneben**: Mit {target} hat sie keinen Wert gemeinsam"
    return "warning", f"Die Fehlrechnung ergibt {wrong_text}. {joint}; {verdict}."


def verdict_monotony(an: Analysis) -> tuple[str, str] | None:
    """Zusatzzeile zum Kästchen; None ohne Kästchen oder ohne berechenbares PN."""
    if an.status != OK or not an.settings.mono:
        return None
    status = B.monotone_status(an.data)
    if status == "widerlegt":
        forced = sum(B.forced_helped(an.data))
        return "warning", ("**Die Zahlen widerlegen die Annahme.** Mindestens "
                           f"{F.percent_down(forced)} % aller Tage müssten Tage sein, an denen der Ausfall pünktlich macht.")
    value = B.monotone_pn(an.data)
    sign, shown = _sign_value(value, F.digits_for((value, value)))
    if status == "erzwungen":
        return "info", f"Die Zahlen selbst schließen solche Tage aus. **PN {sign} {shown}.**"
    return "info", f"Mit der Annahme **PN {sign} {shown}**. Die Zahlen sind mit ihr verträglich, beweisen sie aber nicht."


# --- Experiment 2: zwei Welten -------------------------------------------------------------------------------------------------------------


def overlap_day_range(an: Analysis) -> tuple[int, int]:
    """Eigene Zahlen: kleinste und größte Zahl der Ausfalltage (je 100 Tage), die mit und ohne Ausfall spät sind."""
    low, high = T.overlap_range(an.data)
    return int(low * C.DAYS), int(high * C.DAYS)


def overlap_value(an: Analysis, choice: int) -> Fraction:
    """Reglerwert -> Überschneidung als Anteil. Eigene Zahlen: Tage; Modell: 0 bis 100 als Lage zwischen den beiden Rändern."""
    low, high = T.overlap_range(an.data)
    if an.is_model:
        return low + (high - low) * Fraction(choice, 100)
    return Fraction(choice, C.DAYS)


def has_room(an: Analysis) -> bool:
    low, high = T.overlap_range(an.data)
    return low < high


def verdict_overlap(an: Analysis, table: dict) -> tuple[str, str]:
    blocked = verdict_blocked(an)
    if blocked:
        return blocked
    sign, shown = _sign_value(T.pn_of(table))
    if not has_room(an):
        return "info", f"Für die Ausfalltage lassen die Zahlen nur diese Aufteilung zu (**PN {sign} {shown}**)."
    return "info", f"In dieser Aufteilung ist **PN {sign} {shown}**. Keine der sechs Zahlen ändert sich."


def line_exposed(an: Analysis, table: dict) -> tuple[str, str]:
    """Zusatzzeile nur zu den Ausfalltagen (hängt am Regler)."""
    helped = T.helped_by_group(table)[0]
    if helped == 0:
        return "info", "**Ausfalltage:** An keinem Ausfalltag macht der Ausfall in dieser Aufteilung pünktlich."
    return "warning", (f"**Ausfalltage:** An {F.percent(helped / an.data.exposed)} % der Ausfalltage macht der Ausfall in dieser Aufteilung "
                       "pünktlich; Monotonie gilt dann nicht.")


def line_unexposed(an: Analysis) -> tuple[str, str]:
    """Zusatzzeile nur zu den Tagen ohne Ausfall (hängt nicht am Regler)."""
    forced = B.forced_helped(an.data)[1]
    if forced > 0:
        return "warning", ("**Tage ohne Ausfall:** Die Zahlen erzwingen unter ihnen Tage, an denen ein Ausfall pünktlich gemacht hätte: "
                           f"mindestens {F.percent_down(forced)} % aller Tage. Monotonie ist widerlegt.")
    return "info", ("**Tage ohne Ausfall:** Unter ihnen erzwingen die Zahlen keinen Tag, an dem ein Ausfall pünktlich gemacht hätte.")


# --- Experiment 3: Risikoverhältnisse ------------------------------------------------------------------------------------------------------


def ratio_case(an: Analysis) -> str:
    """'r0_null', 'reicht', 'garantiert_nichts' oder 'nein_obere' (erste zutreffende Zeile)."""
    ratios = B.risk_ratios(an.data)
    if ratios["ausfalltage"] == B.UNBOUNDED:
        return "r0_null"
    if B.over_two(ratios["ausfalltage"]):
        return "reicht"
    return "garantiert_nichts" if an.bounds[1] > C.HALF else "nein_obere"


def verdict_ratio(an: Analysis) -> tuple[str, str]:
    blocked = verdict_blocked(an)
    if blocked:
        return blocked
    case = ratio_case(an)
    exposed = F.ratio(B.risk_ratios(an.data)["ausfalltage"])
    if case == "r0_null":
        return "success", "**r1/r0 ist unbegrenzt, PN = 1:** Kein Ausfalltag wäre ohne Ausfall spät gewesen."
    if case == "reicht":
        return "success", f"**r1/r0 = {exposed} liegt über 2:** Das reicht aus für PN > 1/2."
    if case == "garantiert_nichts":
        return "info", (f"**r1/r0 = {exposed} ist nicht größer als 2 und entscheidet hier nicht über die Hälfte:** „Mehr als die Hälfte“ "
                        "und „höchstens die Hälfte“ sind beide verträglich.")
    lo, hi = an.bounds
    if lo == hi:
        sign, value = _sign_value(hi, F.digits_for(an.bounds))
        head = f"PN {sign} {value}"
    else:
        head = f"PN ist höchstens {F.dec_up(hi, F.digits_for(an.bounds))}"
    return "success", (f"**{head}:** Das Nein folgt aus der oberen Schranke, "
                       f"nicht daraus, dass r1/r0 = {exposed} nicht größer als 2 ist.")


def three_equal(ratios: dict) -> bool:
    """Alle drei Verhältnisse endlich und exakt gleich."""
    values = list(ratios.values())
    return all(isinstance(v, Fraction) for v in values) and len(set(values)) == 1


def ratio_additions(an: Analysis) -> list[tuple[str, str]]:
    if an.status != OK:
        return []
    ratios = B.risk_ratios(an.data)
    trial_over, exposed_over = B.over_two(ratios["versuch"]), B.over_two(ratios["ausfalltage"])
    lines = []
    if trial_over and not exposed_over:
        lines.append(("warning", f"Das Versuchs-RR ({F.ratio(ratios['versuch'])}) liegt über 2, garantiert hier aber nicht, dass PN über 1/2 "
                                 "liegt: Dieser Fall stammt aus der Beobachtung, und zufällige Zuteilung seines Ausfalls ist nicht "
                                 "vorausgesetzt."))
    if exposed_over and not trial_over:
        lines.append(("info", f"Das Ja folgt aus r1/r0, nicht aus dem Versuchs-RR ({F.ratio(ratios['versuch'])})."))
    if three_equal(ratios):
        reason = ""
        if an.is_model and an.settings.rate_calm == an.settings.rate_full:
            reason = " Im Modell liegt das daran, dass beide Ausfallraten gleich sind: Dann hängt der Ausfall nicht am Tagestyp."
        lines.append(("info", f"Die drei Verhältnisse sind gleich.{reason}"))
    return lines


def curve_points(an: Analysis, which: str, steps: int = 100) -> list[tuple[Fraction, Fraction, Fraction]]:
    """(Versuchswert, untere, obere PN-Schranke) bei fester Beobachtung; nur im verträglichen Bereich. `which`: 'p0' oder 'p1'.

    Eigene Zahlen: jeder ganze Tag je 100; Modell: `steps` gleiche Schritte zwischen den Rändern."""
    data = an.data
    low, high = B.admissible_p0(data) if which == "p0" else B.admissible_p1(data)
    if not an.is_model:
        values = [Fraction(k, C.DAYS) for k in range(int(low * C.DAYS), int(high * C.DAYS) + 1)]
    elif low == high:
        values = [low]
    else:
        values = [low + (high - low) * Fraction(k, steps) for k in range(steps + 1)]
    return [(v, *B.pn_bounds(replace(data, **{which: v}))) for v in values]


# --- Experiment 4: Tagestyp -----------------------------------------------------------------------------------------------------------------


def daytype_effect(without, with_type) -> str:
    """Wirkung des Tagestyps beim unbekannten Fall: 'unveraendert', 'enger_gleich' oder 'enger_wechsel'."""
    if with_type == without:
        return "unveraendert"
    return "enger_gleich" if B.judgement(with_type) == B.judgement(without) else "enger_wechsel"


def verdict_daytype_unknown(without, with_type) -> tuple[str, str]:
    """Reine Funktion auf zwei Intervallen (das Intervall mit Tagestyp ist nie breiter)."""
    effect = daytype_effect(without, with_type)
    if effect == "unveraendert":
        return "info", f"Der Tagestyp ändert das Intervall hier **nicht**: {F.interval(without)}."
    before, after = F.interval_pair(without, with_type)
    if effect == "enger_gleich":
        return "info", (f"Mit dem Tagestyp wird das Intervall **enger** ({before} wird {after}), das Urteil bleibt gleich: "
                        f"{JUDGEMENT_WORDS[B.judgement(without)]}.")
    return "success", (f"Mit dem Tagestyp wird das Intervall **enger** ({before} wird {after}), und das Urteil wechselt von "
                       f"„{JUDGEMENT_WORDS[B.judgement(without)]}“ zu „{JUDGEMENT_WORDS[B.judgement(with_type)]}“.")


def verdict_daytype(an: Analysis, choice: str) -> tuple[str, str]:
    if not an.is_model:
        return "info", "Für eigene Zahlen gibt es keinen Tagestyp."
    blocked = verdict_blocked(an)
    if blocked:
        return blocked
    if choice == "unbekannt":
        return verdict_daytype_unknown(an.bounds, B.stratified_bounds(an.data))
    day = next(t for t in an.data.day_types if t.name == choice)
    bounds = B.day_type_bounds(day)
    mine, overall = B.judgement(bounds), B.judgement(an.bounds)
    compare = "dasselbe Urteil wie" if mine == overall else "ein anderes Urteil als"
    knapp = " (knapp)" if B.near_half(bounds) else ""
    if bounds[0] == bounds[1]:
        sign, value = _sign_value(bounds[0], 4)
        result = f"ist PN {sign} {value}"
    else:
        result = f"liegt PN in {F.interval(bounds, 4)}"
    return "info", (f"**Das ist eine andere Frage:** Der Fall ist jetzt ein verspäteter Ausfalltag an einem {DAY_ADJECTIVE[choice]} Tag. Für diese "
                    f"Gruppe {result}: {JUDGEMENT_WORDS[mine]}{knapp}. Das ist {compare} ohne Kenntnis des "
                    f"Tagestyps ({JUDGEMENT_WORDS[overall]}).")


def daytype_rows(an: Analysis, choice: str) -> list[dict]:
    """Balken von Experiment 4; die Auswahl hebt den Balken der gefragten Gruppe hervor."""
    data = an.data
    types = {t.name: t for t in data.day_types}
    rows = [
        {"key": "ohne", "label": "ohne Tagestyp", "bounds": an.bounds},
        {"key": "mit", "label": "mit Tagestyp, Typ des Falls unbekannt", "bounds": B.stratified_bounds(data)},
        {"key": C.DAY_CALM, "label": "Fall an ruhigem Tag", "bounds": B.day_type_bounds(types[C.DAY_CALM]), "gap": True},
        {"key": C.DAY_FULL, "label": "Fall an vollem Tag", "bounds": B.day_type_bounds(types[C.DAY_FULL])},
    ]
    focus = "mit" if choice == "unbekannt" else choice
    for row in rows:
        row["note"] = None
        row["style"] = "main" if row["key"] == focus else "neutral"
    return rows
