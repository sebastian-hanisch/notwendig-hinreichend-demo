"""Die Aussagen der Verdikt-Texte werden gegen eine unabhängig gerechnete Wahrheit geprüft.

Eigene Zahlen: (a) ALLE Eingaben mit Vielfachen von 10 Tagen (34 606 Reglerstellungen) gegen die Aufzählung aller Typentabellen;
(b) 1 500 zufällige Reglerstellungen mit ganzen Tagen je 100 (SplitMix64) samt den Rändern gegen die Aufzählung.
Modell: ALLE 51 984 Reglerstellungen, die Wahrheit wird hier aus den beiden Rändern der Überschneidung neu gerechnet; die Zeile zum
Monotonie-Kästchen wird dort nur an 64 Stellungen geprüft."""

import itertools
import re
from collections import Counter
from fractions import Fraction as F

import pytest

import nuh_bounds as B
import nuh_constants as C
import nuh_evaluation as E
import nuh_scenario as S
import nuh_tables as T
import oracle_tools as O
from nuh_rng import SplitMix64

HALF = F(1, 2)
WORD = {"mehr als die Hälfte": B.JA, "höchstens die Hälfte": B.NEIN, "offen": B.OFFEN}


def number(text: str) -> F:
    return F(text.replace(",", "."))


def intervals_in(text: str) -> list[tuple[F, F]]:
    return [(number(a), number(b)) for a, b in re.findall(r"\[([\d,]+); ([\d,]+)\]", text)]


def encloses(shown, real) -> bool:
    """Angezeigtes Intervall: untere Zahl abgerundet, obere aufgerundet, höchstens 0,001 weiter."""
    return real[0] - F(1, 1000) <= shown[0] <= real[0] and real[1] <= shown[1] <= real[1] + F(1, 1000)


def judge(low, high):
    if low > HALF:
        return B.JA
    return B.NEIN if high <= HALF else B.OFFEN


class Truth:
    """Die Wahrheit einer Eingabe: PN-Spanne, Mindestzahl 'macht pünktlich' je Gruppe, Risikoverhältnisse, naive Rechnung."""

    def __init__(self, pn_low, pn_high, helped_min, helped_max, n11, n10, n01, n00, e0, e1):
        self.low, self.high = pn_low, pn_high
        self.helped_min, self.helped_max = helped_min, helped_max
        self.numbers = (n11, n10, n01, n00, e0, e1)
        exposed = n11 + n10
        late_without = e0 - n01
        r1 = F(n11) / exposed
        r0 = F(late_without) / exposed
        unexposed = n01 + n00
        inf = "inf"
        self.ratio_obs = None if unexposed == 0 else (inf if n01 == 0 else r1 / (F(n01) / unexposed))
        self.ratio_trial = inf if e0 == 0 else F(e1) / e0
        self.ratio_exposed = inf if r0 == 0 else r1 / r0
        if unexposed == 0:
            self.naive = None
        else:
            r_obs = F(n01) / unexposed
            self.naive = (max(F(0), r1 - r_obs) / r1, min(r1, 1 - r_obs) / r1)

    def over_two(self, ratio):
        return ratio == "inf" or ratio > 2


def check_texts(an, truth: Truth, seen: Counter):
    low, high = truth.low, truth.high
    case = E.main_case(an)
    kind, text = E.verdict_main(an)
    seen["haupt " + case] += 1

    if case == "punkt_rand":
        assert low == high and low in (0, 1) and "Grenze dessen, was zur Beobachtung passt" in text
    elif case == "punkt_alle_spaet":
        assert low == high and truth.numbers[1] == 0 and "Weil jeder Ausfalltag spät war" in text
    if case.startswith("punkt_"):
        value = number(re.search(r"PN(?: = 1 − r0)? [=≈] ([\d,]+)", text).group(1))
        assert abs(value - low) <= F(5, 10000)
        assert ("nicht mehr als die Hälfte" in text) == (low <= HALF)
        assert ("also mehr als die Hälfte" in text) == (low > HALF)
    elif case == "ohne_wirkung":
        assert (low, high) == (0, 1) and "engt hier nichts ein" in text
    elif case == B.JA:
        shown = number(re.search(r"mindestens ([\d,]+) %", text).group(1)) / 100
        assert low > HALF and HALF < shown <= low and "also mehr als die Hälfte" in text
    elif case == B.NEIN:
        shown = number(re.search(r"höchstens ([\d,]+) %", text).group(1)) / 100
        assert high <= HALF and high <= shown and shown <= max(HALF, high + F(1, 1000)) and "nicht mehr als die Hälfte" in text
    else:
        assert case == B.OFFEN and low <= HALF < high and (low, high) != (0, 1)
        assert encloses(intervals_in(text)[0], (low, high))
        assert ("Weniger als die Hälfte ist ausgeschlossen." in text) == (low == HALF)

    note = E.knapp_note(an.bounds)
    near = min(abs(low - HALF), abs(high - HALF)) <= F(1, 100)
    assert (note is not None) == near
    if note:
        seen["knapp"] += 1
        if "genau auf 1/2" in note:
            assert HALF in (low, high)
        else:
            distance = number(re.search(r"nur ([\d,]+) von", note).group(1))
            assert abs(distance - min(abs(low - HALF), abs(high - HALF))) <= F(5, 100000)
            side = low if "untere" in note else high
            if "PN liegt" not in note:
                assert abs(side - HALF) == min(abs(low - HALF), abs(high - HALF))

    # Fehlrechnung
    kind, text = E.verdict_naive(an)
    if truth.naive is None:
        assert "keine Tage ohne Ausfall" in text
    else:
        n_low, n_high = truth.naive
        if "**gleich**" in text:
            assert (n_low, n_high) == (low, high)
            seen["naiv gleich"] += 1
        elif "**überlappt**" in text:
            assert (n_low, n_high) != (low, high) and n_low <= high and n_high >= low
            seen["naiv ueberlappt"] += 1
        else:
            assert "**liegt ganz daneben**" in text and (n_low > high or n_high < low)
            seen["naiv daneben"] += 1
        right, wrong = judge(low, high), judge(n_low, n_high)
        if "Urteil gleich" in text:
            assert right == wrong
        else:
            m = re.search(r"Fehlrechnung: (mehr als die Hälfte|höchstens die Hälfte|offen), richtig: "
                          r"(mehr als die Hälfte|höchstens die Hälfte|offen)", text)
            assert (WORD[m.group(1)], WORD[m.group(2)]) == (wrong, right) and wrong != right
        if "weil beide Ausfallraten" in text or "beide Ausfallraten gleich sind" in text:
            assert an.is_model and an.settings.rate_calm == an.settings.rate_full

    # Risikoverhältnisse
    kind, text = E.verdict_ratio(an)
    ratio_case = E.ratio_case(an)
    seen["verhaeltnis " + ratio_case] += 1
    if ratio_case == "r0_null":
        assert truth.ratio_exposed == "inf" and low == high == 1 and "unbegrenzt" in text
    elif ratio_case == "reicht":
        assert truth.ratio_exposed != "inf" and truth.ratio_exposed > 2 and low > HALF and "reicht aus für PN > 1/2" in text
    elif ratio_case == "garantiert_nichts":
        assert not truth.over_two(truth.ratio_exposed) and low <= HALF < high and "entscheidet hier nicht über die Hälfte" in text
        assert "garantiert" not in text                            # bei r1/r0 > 1 ist eine positive untere Schranke garantiert
    else:
        assert not truth.over_two(truth.ratio_exposed) and high <= HALF and "Das Nein folgt aus der oberen Schranke" in text
        if low == high:                                                           # ein Punkt: derselbe Wert, keine Spanne
            assert abs(number(re.search(r"PN [=≈] ([\d,]+)", text).group(1)) - high) <= F(5, 10000)
        else:
            shown = number(re.search(r"höchstens ([\d,]+)", text).group(1))
            assert high <= shown <= high + F(1, 1000)
    additions = [t for _, t in E.ratio_additions(an)]
    for line in additions:
        if "Versuchs-RR" in line and "garantiert hier aber nicht" in line:
            assert truth.over_two(truth.ratio_trial) and not truth.over_two(truth.ratio_exposed) and low <= HALF
            seen["zusatz versuch"] += 1
        elif "Das Ja folgt aus r1/r0" in line:
            assert truth.over_two(truth.ratio_exposed) and not truth.over_two(truth.ratio_trial) and low > HALF
            seen["zusatz ja"] += 1
        else:
            assert "Die drei Verhältnisse sind gleich." in line
            assert truth.ratio_obs == truth.ratio_trial == truth.ratio_exposed != "inf"
            seen["zusatz gleich"] += 1
            if "beide Ausfallraten gleich sind" in line:
                assert an.is_model and an.settings.rate_calm == an.settings.rate_full
    wants = {
        "garantiert hier aber nicht": truth.over_two(truth.ratio_trial) and not truth.over_two(truth.ratio_exposed),
        "Das Ja folgt aus r1/r0": truth.over_two(truth.ratio_exposed) and not truth.over_two(truth.ratio_trial),
        "Die drei Verhältnisse sind gleich.": truth.ratio_obs is not None and truth.ratio_obs != "inf"
        and truth.ratio_obs == truth.ratio_trial == truth.ratio_exposed,
    }
    for fragment, expected in wants.items():
        assert any(fragment in line for line in additions) == expected, fragment

    # Zusatzzeile zu den Tagen ohne Ausfall (hängt nicht am Regler)
    kind, text = E.line_unexposed(an)
    forced_unexposed = truth.helped_min[1]
    if "erzwingen unter ihnen" in text or "Die Zahlen erzwingen" in text:
        assert forced_unexposed > 0 and "Monotonie ist widerlegt" in text
        assert kind == "warning"
    else:
        assert forced_unexposed == 0 and "keinen Tag" in text


def check_monotony(an_mono, truth: Truth, seen: Counter):
    line = E.verdict_monotony(an_mono)
    kind, text = line
    refuted = sum(truth.helped_min) > 0
    forced = sum(truth.helped_max) == 0
    if refuted:
        assert "widerlegen die Annahme" in text
        shown = number(re.search(r"Mindestens ([\d,]+) %", text).group(1)) / 100
        total = F(sum(truth.helped_min)) / sum(truth.numbers[:4])
        assert 0 < shown <= total
        seen["mono widerlegt"] += 1
    elif forced:
        assert "Die Zahlen selbst schließen solche Tage aus" in text
        seen["mono erzwungen"] += 1
    else:
        assert "beweisen sie aber nicht" in text
        seen["mono offen"] += 1
    if not refuted:
        n11, n10, n01, n00, e0, e1 = truth.numbers
        by_assumption = F(n11 + n01 - e0) / n11 if n11 else None
        value = number(re.search(r"PN [=≈] ([\d,]+)", text).group(1))
        assert abs(value - by_assumption) <= F(5, 10000)
    rows = {r["key"]: r for r in E.state_rows(an_mono)}
    assert (rows["beide"]["bounds"] is None) == refuted


def check_overlap(an, table, overlap_share, helped_exposed_share, exposed_pn, seen: Counter):
    """Experiment 2: Verdikt und die beiden Zusatzzeilen bei einer Reglerstellung."""
    generated = T.six_numbers(table)
    data = an.data
    assert generated == {"a": data.a, "b": data.b, "c": data.c, "d": data.d, "p0": data.p0, "p1": data.p1}
    assert min(table.values()) >= 0 and table[(1, 1, 1)] == overlap_share
    kind, text = E.verdict_overlap(an, table)
    value = number(re.search(r"PN [=≈] ([\d,]+)", text).group(1))
    assert abs(value - exposed_pn) <= F(5, 10000)
    low, high = T.overlap_range(data)
    assert ("lassen die Zahlen nur diese Aufteilung zu" in text) == (low == high)
    assert ("Keine der sechs Zahlen ändert sich" in text) == (low < high)
    kind, text = E.line_exposed(an, table)
    if helped_exposed_share == 0:
        assert "An keinem Ausfalltag" in text and "Monotonie" not in text
        seen["ausfalltage keiner"] += 1
    else:
        shown = number(re.search(r"An ([\d,]+) % der Ausfalltage", text).group(1))
        assert shown > 0 and abs(shown / 100 - helped_exposed_share) <= F(6, 10000)
        assert "Monotonie gilt dann nicht" in text
        seen["ausfalltage manche"] += 1


# --- Eigene Zahlen, alle Vielfachen von 10 ---------------------------------------------------------------------------------------------------

SMALL = O.all_tables_by_data(10)


def own_analysis(n11, n10, n01, n00, e0, e1, scale, mono=False):
    return E.analyse(S.Settings(source=C.SOURCE_OWN, x=(n11 + n10) * scale, x_late=n11 * scale, nx_late=n01 * scale, exp0=e0 * scale,
                                exp1=e1 * scale, mono=mono))


def truth_from_tables(key, tables):
    n11, n10, n01, n00, e0, e1 = key
    values = [O.pn(t) for t in tables]
    mins = (min(O.helped(t)[0] for t in tables), min(O.helped(t)[1] for t in tables))
    maxs = (max(O.helped(t)[0] for t in tables), max(O.helped(t)[1] for t in tables))
    return Truth(min(values), max(values), mins, maxs, *key)


def check_blocked(an, key, tables):
    n11, n10, n01, n00, e0, e1 = key
    kind, text = E.verdict_main(an)
    assert kind == "warning"
    if not tables:
        assert an.status == E.CONTRADICTION and "Keine Typentabelle erzeugt Beobachtung und Versuch zugleich" in text
    else:
        assert an.status == E.UNDEFINED and n11 == 0 and "Es gibt keinen verspäteten Ausfalltag" in text
    assert E.verdict_ratio(an) == E.verdict_overlap(an, {}) == (kind, text)
    assert E.verdict_naive(an) is None and E.verdict_monotony(an) is None and E.ratio_additions(an) == []


def test_alle_eingaben_mit_vielfachen_von_zehn_tagen():
    seen = Counter()
    for obs in O.compositions(10, 4):
        for e0, e1 in itertools.product(range(11), repeat=2):
            key = (*obs, e0, e1)
            an = own_analysis(*key, 10)
            tables = SMALL.get(key, [])
            assert an.status == (E.CONTRADICTION if not tables else E.UNDEFINED if obs[0] == 0 else E.OK)
            if an.status != E.OK:
                check_blocked(an, key, tables)
                seen["blockiert " + an.status] += 1
                continue
            truth = truth_from_tables(key, tables)
            assert an.bounds == (truth.low, truth.high), key
            check_texts(an, truth, seen)
            check_monotony(own_analysis(*key, 10, mono=True), truth, seen)
            low, high = E.overlap_day_range(an)
            overlaps = sorted({O.overlap(t) * 10 for t in tables})
            assert (low, high) == (overlaps[0], overlaps[-1])
            for choice in {low, (low + high) // 2, high}:
                table = T.type_table(an.data, E.overlap_value(an, choice))
                k = F(choice, 10)
                helped_share = F(e0 - obs[2] - k) / (obs[0] + obs[1])       # (y0 = 1) minus Überschneidung, je Ausfalltag
                check_overlap(an, table, F(choice, 100), helped_share, F(obs[0] - k) / obs[0], seen)
    # jeder Fall kommt vor
    for name in ("haupt punkt_rand", "haupt punkt_alle_spaet", "haupt ohne_wirkung", "haupt ja", "haupt nein", "haupt offen",
                 "knapp", "naiv gleich", "naiv ueberlappt", "naiv daneben", "verhaeltnis r0_null", "verhaeltnis reicht",
                 "verhaeltnis garantiert_nichts", "verhaeltnis nein_obere", "zusatz versuch", "zusatz ja", "zusatz gleich",
                 "mono widerlegt", "mono erzwungen", "mono offen", "ausfalltage keiner", "ausfalltage manche",
                 "blockiert widerspruch", "blockiert undefiniert"):
        assert seen[name] > 0, name


def random_own_inputs(seed, count):
    """Zufällige Reglerstellungen mit ganzen Tagen je 100: aus gezogenen Typentabellen (verträglich) und frei gezogen."""
    rng = SplitMix64(seed)
    out = []
    while len(out) < count:
        if len(out) % 5 == 4:                               # jede fünfte frei, meist unverträglich
            x = rng.below(101)
            out.append((rng.below(x + 1), None, rng.below(101 - x), x, rng.below(101), rng.below(101)))
            continue
        cuts = sorted(rng.below(101) for _ in range(7))
        counts = [b - a for a, b in zip([0, *cuts], [*cuts, 100])]
        table = dict(zip(O.CELLS, counts))
        n11, n10, n01, n00, e0, e1 = O.six_of(table)
        out.append((n11, None, n01, n11 + n10, e0, e1))
    return [(n11, x - n11, n01, 100 - x - n01, e0, e1) for n11, _, n01, x, e0, e1 in out]


EDGES = [(15, 5, 20, 60, 20, 60), (15, 5, 20, 60, 40, 60), (15, 5, 20, 60, 30, 15), (15, 5, 20, 60, 30, 95),
         (15, 5, 20, 60, 30, 20), (15, 5, 20, 60, 38, 60), (15, 5, 0, 80, 0, 60), (60, 40, 0, 0, 30, 60),
         (100, 0, 0, 0, 0, 100), (100, 0, 0, 0, 100, 100), (1, 0, 99, 0, 99, 100), (1, 0, 0, 99, 0, 1),
         (10, 10, 20, 60, 25, 60), (10, 10, 20, 60, 35, 60), (0, 20, 20, 60, 30, 60), (20, 0, 80, 0, 80, 100),
         (15, 5, 20, 60, 28, 60), (15, 5, 20, 60, 33, 60), (50, 49, 0, 1, 49, 50), (2, 1, 97, 0, 98, 99)]


def test_zufaellige_und_randeingaben_mit_ganzen_tagen():
    seen = Counter()
    for key in EDGES + random_own_inputs(60606, 1500):
        n11, n10, n01, n00, e0, e1 = key
        an = own_analysis(*key, 1)
        tables = list(O.brute_tables(*key))
        assert an.status == (E.CONTRADICTION if not tables else E.UNDEFINED if n11 == 0 else E.OK), key
        if an.status != E.OK:
            check_blocked(an, key, tables)
            seen["blockiert " + an.status] += 1
            continue
        truth = truth_from_tables(key, tables)
        assert an.bounds == (truth.low, truth.high), key
        check_texts(an, truth, seen)
        check_monotony(own_analysis(*key, 1, mono=True), truth, seen)
        low, high = E.overlap_day_range(an)
        for choice in {low, (low + high) // 2, high}:
            table = T.type_table(an.data, E.overlap_value(an, choice))
            helped_share = F(e0 - n01 - choice) / (n11 + n10)
            check_overlap(an, table, F(choice, 100), helped_share, F(n11 - choice, n11), seen)
        assert (low == high) == (len({O.overlap(t) for t in tables}) == 1)
    for name in ("haupt ja", "haupt nein", "haupt offen", "haupt punkt_rand", "haupt punkt_alle_spaet", "knapp",
                 "blockiert widerspruch", "blockiert undefiniert", "mono widerlegt", "mono offen", "mono erzwungen"):
        assert seen[name] > 0, name


def test_unpassende_eingabe_meldet_sich():
    for kwargs in ({"x": 10, "x_late": 11}, {"x": 30, "nx_late": 71}):
        an = E.analyse(S.Settings(source=C.SOURCE_OWN, **kwargs))
        kind, text = E.verdict_main(an)
        assert an.status == E.INPUT_ERROR and kind == "warning" and "PN wird nicht berechnet" in text
        assert E.verdict_ratio(an) == (kind, text) and E.verdict_naive(an) is None
    with pytest.raises(ValueError):
        S.input_problem(101, 0, 0, 0, 0)
    with pytest.raises(ValueError):
        S.own_data(10, 11, 0, 0, 0)


# --- Maschinentag: alle 51 984 Reglerstellungen ----------------------------------------------------------------------------------------------

SHARES = range(C.SHARE_MIN, C.SHARE_MAX + 1, C.SHARE_STEP)
RATES = range(C.RATE_MIN, C.RATE_MAX + 1, C.RATE_STEP)
PAIRS = list(itertools.product(range(C.DOWN_MIN, C.DOWN_MAX + 1), range(C.DEADLINE_MIN, C.DEADLINE_MAX + 1)))


def truth_model(data) -> Truth:
    """PN-Spanne aus den beiden Rändern der Überschneidung, hier unabhängig von den Formeln der Demo geschrieben."""
    n11, n10, n01, n00 = data.a, data.b, data.c, data.d
    exposed = n11 + n10
    late_without = data.p0 - n01
    k_low, k_high = max(F(0), n11 + late_without - exposed), min(n11, late_without)
    pn_low, pn_high = (n11 - k_high) / n11, (n11 - k_low) / n11
    unexposed_late_with = data.p1 - n11
    unexposed = n01 + n00
    helped_min = (max(F(0), late_without - n11), max(F(0), n01 - unexposed_late_with))
    helped_max = (min(n10, late_without), min(n01, unexposed - unexposed_late_with))
    return Truth(pn_low, pn_high, helped_min, helped_max, n11, n10, n01, n00, data.p0, data.p1)


def check_daytype(an, truth, seen):
    data = an.data
    parts_low = parts_high = F(0)
    for t in data.day_types:
        r1, r0 = t.p1, t.p0
        weight = t.weight * t.rate * r1 / data.a
        parts_low += weight * max(F(0), r1 - r0) / r1
        parts_high += weight * min(r1, 1 - r0) / r1
    kind, text = E.verdict_daytype(an, "unbekannt")
    assert parts_low == truth.low and parts_high <= truth.high            # untere Schranke bewegt sich nie, nie breiter
    if "ändert das Intervall hier **nicht**" in text:
        assert (parts_low, parts_high) == (truth.low, truth.high)
        seen["tag unveraendert"] += 1
    else:
        assert parts_high < truth.high
        assert "das Urteil bleibt gleich" in text and judge(parts_low, parts_high) == judge(truth.low, truth.high)
        shown = intervals_in(text)
        assert shown[0] != shown[1]
        seen["tag enger"] += 1
    for choice in ("ruhig", "voll"):
        day = next(t for t in data.day_types if t.name == choice)
        low = max(F(0), day.p1 - day.p0) / day.p1
        high = min(day.p1, 1 - day.p0) / day.p1
        kind, text = E.verdict_daytype(an, choice)
        assert "Das ist eine andere Frage" in text
        real = judge(low, high)
        said = WORD[re.search(r"(?:liegt PN in \[[^\]]+\]|ist PN [=≈] [\d,]+): (mehr als die Hälfte|höchstens die Hälfte|offen)",
                              text).group(1)]
        assert said == real
        if low == high:                                                           # Stillstand 4, Frist 2, voller Tag
            assert abs(number(re.search(r"ist PN [=≈] ([\d,]+)", text).group(1)) - low) <= F(5, 100000)
            assert not intervals_in(text)
        else:
            assert encloses(intervals_in(text)[0], (low, high))
        assert ("dasselbe Urteil" in text) == (real == judge(truth.low, truth.high))
        assert ("(knapp)" in text) == (min(abs(low - HALF), abs(high - HALF)) <= F(1, 100))


@pytest.mark.parametrize("down, deadline", PAIRS)
def test_maschinentag_alle_reglerstellungen(down, deadline):
    seen = Counter()
    for share, calm, full in itertools.product(SHARES, RATES, RATES):
        an = E.analyse(S.Settings(share=share, rate_calm=calm, rate_full=full, down=down, deadline=deadline))
        assert an.status == E.OK                                           # im Modell nie blockiert
        truth = truth_model(an.data)
        assert an.bounds == (truth.low, truth.high)
        check_texts(an, truth, seen)
        assert B.monotone_status(an.data) == "offen"                       # im Modell nie widerlegt und nie erzwungen
        assert truth.helped_min == (0, 0) and sum(truth.helped_max) > 0
        check_daytype(an, truth, seen)
        # Experiment 2 an drei Reglerstellungen, je Stellung reihum
        position = (0, 50, 100)[(share // 10 + calm // 5 + full // 5) % 3]
        k_low, k_high = T.overlap_range(an.data)
        k = k_low + (k_high - k_low) * F(position, 100)
        table = T.type_table(an.data, E.overlap_value(an, position))
        late_without = an.data.p0 - an.data.c
        exposed = an.data.a + an.data.b
        check_overlap(an, table, k, (late_without - k) / exposed, (an.data.a - k) / an.data.a, seen)
    assert sum(v for key, v in seen.items() if key.startswith("haupt ")) == 9 * 19 * 19


def test_monotonie_kaestchen_im_modell():
    for down, deadline in PAIRS:
        for share, calm, full in ((10, 5, 95), (90, 95, 5), (50, 50, 50), (30, 10, 60)):
            an = E.analyse(S.Settings(share=share, rate_calm=calm, rate_full=full, down=down, deadline=deadline, mono=True))
            check_monotony(an, truth_model(an.data), Counter())


def test_verdikt_tagestyp_reine_funktion():
    same = (F(1, 4), F(3, 4))
    assert "nicht" in E.verdict_daytype_unknown(same, same)[1]
    assert "das Urteil bleibt gleich: offen" in E.verdict_daytype_unknown(same, (F(1, 4), F(2, 3)))[1]
    wechsel = E.verdict_daytype_unknown(same, (F(3, 5), F(3, 4)))
    assert wechsel[0] == "success" and "von „offen“ zu „mehr als die Hälfte“" in wechsel[1]
    assert E.daytype_effect(same, (F(1, 4), F(1, 2))) == "enger_wechsel"
    eigen = E.analyse(S.Settings(source=C.SOURCE_OWN))
    assert E.verdict_daytype(eigen, "ruhig") == ("info", "Für eigene Zahlen gibt es keinen Tagestyp.")


def test_kurven_ueber_p0_und_p1():
    for settings in (S.Settings(), S.Settings(source=C.SOURCE_OWN)):
        an = E.analyse(settings)
        p0_curve, p1_curve = E.curve_points(an, "p0"), E.curve_points(an, "p1")
        lo0, hi0 = B.admissible_p0(an.data)
        assert (p0_curve[0][0], p0_curve[-1][0]) == (lo0, hi0)
        assert len({(low, high) for _, low, high in p1_curve}) == 1 and p1_curve[0][1:] == an.bounds   # p1 ändert nichts
        assert (p0_curve[0][1], p0_curve[-1][2]) == (1, 0)                                           # PN = 1 bis PN = 0
    assert len(E.curve_points(E.analyse(S.Settings(source=C.SOURCE_OWN)), "p0")) == 21
    assert len(E.curve_points(E.analyse(S.Settings()), "p1")) == 101
