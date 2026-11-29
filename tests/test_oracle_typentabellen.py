"""Orakel: Schranken und Regeln gegen die Aufzählung ganzzahliger Typentabellen und gegen lineare Programme (HiGHS).

Zufallsinstanzen kommen aus dem eigenen SplitMix64-Generator."""

import itertools
from fractions import Fraction as F

import pytest
from scipy.optimize import linprog

import nuh_bounds as B
import nuh_evaluation as E
import nuh_tables as T
import oracle_tools as O
from nuh_rng import SplitMix64
from nuh_scenario import Data

DAYS = 40


def data_of(n11, n10, n01, n00, e0, e1):
    n = n11 + n10 + n01 + n00
    return Data(a=F(n11, n), b=F(n10, n), c=F(n01, n), d=F(n00, n), p0=F(e0, n), p1=F(e1, n))


def random_instances(seed, count, days=DAYS):
    """Verträgliche Instanzen: erst eine Typentabelle ziehen (acht Zellen), dann ihre Daten nehmen."""
    rng = SplitMix64(seed)
    out = []
    while len(out) < count:
        table = {cell: 0 for cell in O.CELLS}
        for _ in range(days):
            table[O.CELLS[rng.below(8)]] += 1
        numbers = O.six_of(table)
        if numbers[0] > 0 and numbers[3] > 0:
            out.append((table, numbers))
    return out


INSTANCES = random_instances(3003, 250)


def test_pn_ps_pns_sind_genau_die_spanne_aller_tabellen():
    for truth, numbers in INSTANCES:
        data = data_of(*numbers)
        tables = list(O.brute_tables(*numbers))
        assert B.compatible(data) and tables
        assert B.pn_bounds(data) == O.value_range(tables, O.pn)
        assert B.ps_bounds(data) == O.value_range(tables, O.ps)
        assert B.pns_bounds(data) == O.value_range(tables, O.pns)
        assert B.pn_bounds(data)[0] <= O.pn(truth) <= B.pn_bounds(data)[1]            # die Wahrheit liegt im Intervall
        lo, hi = T.overlap_range(data)
        assert (lo * DAYS, hi * DAYS) == O.value_range(tables, O.overlap)


def lp(data, objective):
    """Kleinster und größter Wert von `objective` über alle Verteilungen auf den acht Zellen mit diesen sechs Zahlen."""
    rows = [[1.0] * 8]
    rhs = [1.0]
    for (x, y), value in (((1, 1), data.a), ((1, 0), data.b), ((0, 1), data.c), ((0, 0), data.d)):
        rows.append([1.0 if (cell[0] == x and cell[1 + x] == y) else 0.0 for cell in O.CELLS])
        rhs.append(float(value))
    rows.append([float(cell[1]) for cell in O.CELLS])
    rhs.append(float(data.p0))
    rows.append([float(cell[2]) for cell in O.CELLS])
    rhs.append(float(data.p1))
    out = []
    for sign in (1, -1):
        res = linprog([sign * v for v in objective], A_eq=rows, b_eq=rhs, bounds=[(0, None)] * 8, method="highs")
        assert res.status == 0, res.message
        out.append(sign * res.fun)
    return out


def test_pn_schranken_gegen_das_lineare_programm():
    objective = [1.0 if cell == (1, 0, 1) else 0.0 for cell in O.CELLS]
    for _, numbers in INSTANCES[:80]:
        data = data_of(*numbers)
        low, high = lp(data, objective)
        lo, hi = B.pn_bounds(data)
        assert abs(low / float(data.a) - float(lo)) < 1e-8 and abs(high / float(data.a) - float(hi)) < 1e-8


def trial_only_lp(p0, p1, px=None):
    """PN-Intervall nur aus dem Versuch (Beobachtung unbekannt) nach Charnes-Cooper: PN = q(1,0,1) / P(X=1, Y=1)."""
    objective = [1.0 if cell == (1, 0, 1) else 0.0 for cell in O.CELLS] + [0.0]
    rows = [[1.0] * 8 + [-1.0], [float(c[1]) for c in O.CELLS] + [-float(p0)], [float(c[2]) for c in O.CELLS] + [-float(p1)],
            [1.0 if (c[0] == 1 and c[2] == 1) else 0.0 for c in O.CELLS] + [0.0]]
    rhs = [0.0, 0.0, 0.0, 1.0]
    if px is not None:
        rows.append([float(c[0]) for c in O.CELLS] + [-float(px)])
        rhs.append(0.0)
    out = []
    for sign in (1, -1):
        res = linprog([sign * v for v in objective], A_eq=rows, b_eq=rhs, bounds=[(0, None)] * 9, method="highs")
        assert res.status == 0, res.message
        out.append(sign * res.fun)
    return out


@pytest.mark.parametrize("p0, p1", [(F(3, 10), F(3, 5)), (F(9, 10), F(1, 10)), (F(1, 100), F(99, 100)), (F(0), F(3, 5)),
                                    (F(1), F(3, 5))])
def test_balken_nur_versuch_gegen_das_lineare_programm(p0, p1):
    low, high = trial_only_lp(p0, p1)
    want = B.experiment_only_bounds(Data(a=F(1, 2), b=F(1, 2), c=F(0), d=F(0), p0=p0, p1=p1))
    assert low == pytest.approx(float(want[0]), abs=1e-8) and high == pytest.approx(float(want[1]), abs=1e-8)


def test_mit_bekanntem_anteil_der_ausfalltage_ist_nur_versuch_enger():
    """Gegenbeispiel zum Zusatz auf der Seite: 90 % Ausfalltage, p0 = p1 = 90 %: PN höchstens 1/8 (von Hand: (1/10)/(4/5))."""
    low, high = trial_only_lp(F(9, 10), F(9, 10), px=F(9, 10))
    by_hand = (1 - F(9, 10)) / (F(9, 10) - (1 - F(9, 10)))
    assert by_hand == F(1, 8)
    assert low == pytest.approx(0.0, abs=1e-8) and high == pytest.approx(0.125, abs=1e-8)


# --- Verdikte gegen ALLE Tabellen mit 10 Tagen ----------------------------------------------------------------------------------------------

SMALL_DAYS = 10
SMALL = O.all_tables_by_data(SMALL_DAYS)


def small_inputs():
    for obs in O.compositions(SMALL_DAYS, 4):
        for e0 in range(SMALL_DAYS + 1):
            for e1 in range(SMALL_DAYS + 1):
                yield (*obs, e0, e1)


def test_aufzaehlung_hat_alle_tabellen():
    assert sum(len(v) for v in SMALL.values()) == 19448                       # Binomialkoeffizient (17 über 7)
    assert len(list(small_inputs())) == 286 * 121


def test_verdikt_regeln_gegen_alle_tabellen():
    seen = set()
    for key in small_inputs():
        n11, n10, n01, n00, e0, e1 = key
        data = data_of(*key)
        tables = SMALL.get(key, [])
        assert B.compatible(data) == bool(tables), key
        if not tables:
            seen.add("widerspruch")
            continue
        assert (B.monotone_status(data) == "widerlegt") == (not any(sum(O.helped(t)) == 0 for t in tables)), key
        every = all(sum(O.helped(t)) == 0 for t in tables)
        assert (B.monotone_status(data) == "erzwungen") == every, key
        seen.add("monotonie " + B.monotone_status(data))
        minima = (min(O.helped(t)[0] for t in tables), min(O.helped(t)[1] for t in tables))
        assert tuple(v * SMALL_DAYS for v in B.forced_helped(data)) == minima, key
        if n11 == 0:
            seen.add("undefiniert")
            continue
        values = {O.pn(t) for t in tables}
        lo, hi = B.pn_bounds(data)
        assert (lo, hi) == (min(values), max(values)), key
        kind = B.point_kind(data)
        assert (kind is not None) == (len(values) == 1), key
        if kind:
            seen.add("punkt " + kind)
            # 'Rand': der Versuchswert p0 liegt an der Grenze dessen, was zur Beobachtung passt
            e0_values = {k[4] for k in SMALL if k[:4] == key[:4]}
            assert (kind == "rand") == (e0 in (min(e0_values), max(e0_values))), key
            if kind == "alle_spaet":
                assert n10 == 0, key
        # Experiment 2: ohne Spielraum genau dann, wenn alle Tabellen dieselbe Überschneidung haben
        low, high = T.overlap_range(data)
        assert (low == high) == (len({O.overlap(t) for t in tables}) == 1) == (len(values) == 1), key
    assert seen == {"widerspruch", "undefiniert", "punkt rand", "punkt alle_spaet", "monotonie widerlegt", "monotonie erzwungen",
                    "monotonie offen"}


def test_nur_beobachtung_laesst_pn_bei_null_bis_eins():
    """Für jede Beobachtung mit verspäteten Ausfalltagen gibt es Tabellen mit PN = 0 und mit PN = 1 (die Versuchszahlen frei)."""
    for obs in O.compositions(SMALL_DAYS, 4):
        if obs[0] == 0:
            continue
        values = {O.pn(t) for key, tables in SMALL.items() if key[:4] == obs for t in tables}
        assert (min(values), max(values)) == (0, 1), obs


def test_balken_nur_versuch_gegen_alle_tabellen_mit_unbekannter_beobachtung():
    for e0 in range(SMALL_DAYS + 1):
        for e1 in range(1, SMALL_DAYS + 1):
            values = {O.pn(t) for key, tables in SMALL.items() if key[4] == e0 and key[5] == e1 and key[0] > 0 for t in tables}
            data = Data(a=F(1, 2), b=F(1, 2), c=F(0), d=F(0), p0=F(e0, SMALL_DAYS), p1=F(e1, SMALL_DAYS))
            assert (min(values), max(values)) == B.experiment_only_bounds(data), (e0, e1)


# --- Eigenschaften ----------------------------------------------------------------------------------------------------------------------------


def test_vervielfachen_aller_tage_aendert_nichts():
    for _, numbers in INSTANCES[:40]:
        one, seven = data_of(*numbers), data_of(*(7 * v for v in numbers))
        assert (B.pn_bounds(one), B.ps_bounds(one), B.pns_bounds(one)) == (B.pn_bounds(seven), B.ps_bounds(seven), B.pns_bounds(seven))


def test_pn_haengt_nicht_an_p1_und_ps_nicht_an_p0():
    for _, (n11, n10, n01, n00, e0, e1) in INSTANCES[:40]:
        base = (n11, n10, n01, n00, e0, e1)
        pn_values = {B.pn_bounds(data_of(n11, n10, n01, n00, e0, k)) for k in range(n11, DAYS - n10 + 1)}
        ps_values = {B.ps_bounds(data_of(n11, n10, n01, n00, k, e1)) for k in range(n01, DAYS - n00 + 1)}
        assert pn_values == {B.pn_bounds(data_of(*base))} and ps_values == {B.ps_bounds(data_of(*base))}
        # und die Aufzählung bestätigt es für ein zweites p1
        other = n11 if e1 != n11 else DAYS - n10
        assert O.value_range(list(O.brute_tables(n11, n10, n01, n00, e0, other)), O.pn) == B.pn_bounds(data_of(*base))


def test_umbenennen_vertauscht_pn_und_ps():
    for _, (n11, n10, n01, n00, e0, e1) in INSTANCES[:60]:
        renamed = data_of(n00, n01, n10, n11, DAYS - e1, DAYS - e0)
        assert B.pn_bounds(renamed) == B.ps_bounds(data_of(n11, n10, n01, n00, e0, e1))


def test_pns_ist_die_gewichtete_summe():
    for _, numbers in INSTANCES[:80]:
        data = data_of(*numbers)
        pn, ps, pns = B.pn_bounds(data), B.ps_bounds(data), B.pns_bounds(data)
        assert all(pns[i] == data.a * pn[i] + data.d * ps[i] for i in (0, 1))
    for table, _ in INSTANCES[:20]:
        data = data_of(*O.six_of(table))
        assert O.pns(table) == data.a * O.pn(table) + data.d * O.ps(table)


def test_monotonie_punkt_ist_die_untere_schranke_und_die_einzige_monotone_tabellenzahl():
    hits = 0
    for _, numbers in INSTANCES:
        data = data_of(*numbers)
        monotone = [t for t in O.brute_tables(*numbers) if sum(O.helped(t)) == 0]
        assert bool(monotone) == B.monotone_compatible(data)
        if monotone:
            hits += 1
            assert {O.pn(t) for t in monotone} == {B.monotone_pn(data)} == {B.pn_bounds(data)[0]}
    assert hits >= 20


def test_r1_ueber_zwei_r0_genau_bei_urteil_ja():
    for _, numbers in INSTANCES:
        data = data_of(*numbers)
        ratio = B.risk_ratios(data)["ausfalltage"]
        truth_all_over_half = min(O.pn(t) for t in O.brute_tables(*numbers)) > F(1, 2)
        assert B.over_two(ratio) == truth_all_over_half == (B.judgement(B.pn_bounds(data)) == B.JA), numbers


def test_exogen_rr_ueber_zwei_erzwingt_pn_ueber_halb():
    """Gezogene Typentabellen unter Exogenität (Anteile nie, nur mit, nur ohne, immer)."""
    rng = SplitMix64(4004)
    used = over = 0
    for _ in range(3000):
        never, only_with, only_without, always = (rng.below(21) for _ in range(4))
        total = never + only_with + only_without + always
        if only_with + always == 0:
            continue
        used += 1
        p1, p0 = F(only_with + always, total), F(only_without + always, total)
        truth = F(only_with, only_with + always)
        lo, hi = B.exo_bounds(p1, p0)
        assert lo <= truth <= hi
        if p0 == 0 or p1 / p0 > 2:
            over += 1
            assert truth > F(1, 2)
        assert (lo > F(1, 2)) == (p0 == 0 or p1 / p0 > 2)
    assert used > 2500 and over > 200


# --- Tagestyp ---------------------------------------------------------------------------------------------------------------------------------


def random_strata(rng):
    out = []
    for _ in range(2 + rng.below(2)):
        m = 1 + rng.below(8)                  # Ausfalltage
        u = rng.below(7)                      # Tage ohne Ausfall
        late = rng.below(m + 1)               # verspätete Ausfalltage
        k0 = rng.below(m + 1)                 # Ausfalltage, die ohne Ausfall spät wären
        c_late = rng.below(u + 1)
        out.append((late, m - late, c_late, u - c_late, c_late + k0, late))
    return out


def strata_truth(strata):
    """Je Schicht alle Tabellen aufzählen, die Zahl der notwendigen Ausfalltage sammeln und über die Schichten addieren."""
    sets = [{t[(1, 0, 1)] for t in O.brute_tables(*s)} for s in strata]
    sums = {sum(combo) for combo in itertools.product(*sets)}
    total = sum(s[0] for s in strata)
    return F(min(sums), total), F(max(sums), total)


def test_schichtung_gegen_die_aufzaehlung_je_schicht():
    rng = SplitMix64(5005)
    done = equal_low = equal_high = 0
    while done < 400:
        strata = random_strata(rng)
        if sum(s[0] for s in strata) == 0:
            continue
        done += 1
        got = B.counted_strata_bounds(strata)
        assert got == strata_truth(strata), strata
        pooled = tuple(sum(s[i] for s in strata) for i in range(6))
        agg = O.value_range(list(O.brute_tables(*pooled)), O.pn)
        assert agg[0] <= got[0] <= got[1] <= agg[1], strata                    # nie breiter
        # Gleichheitsregeln (Dawid und Musio, Abschnitt 15.3, auf r1z, r0z je Schicht übertragen)
        m = [s[0] + s[1] for s in strata]
        late = [s[0] for s in strata]
        k0 = [s[4] - s[2] for s in strata]
        low_side = [late[i] - k0[i] for i in range(len(strata))]
        high_side = [late[i] + k0[i] - m[i] for i in range(len(strata))]
        same = lambda values: all(v >= 0 for v in values) or all(v <= 0 for v in values)       # noqa: E731
        assert (got[0] == agg[0]) == same(low_side), strata
        assert (got[1] == agg[1]) == same(high_side), strata
        equal_low += got[0] == agg[0]
        equal_high += got[1] == agg[1]
        assert B.counted_strata_bounds(list(reversed(strata))) == got          # Reihenfolge der Schichten egal
    assert 50 < equal_low < 350 and 50 < equal_high < 350                       # beide Seiten der Regeln kommen vor


def test_hundert_tage_mit_tagestyp():
    import nuh_constants as C
    full, calm = C.HUNDRED_BY_TYPE[C.DAY_FULL], C.HUNDRED_BY_TYPE[C.DAY_CALM]
    assert tuple(full[i] + calm[i] for i in range(6)) == (15, 5, 20, 60, 30, 60)
    assert (sum(full[:4]), sum(calm[:4])) == (40, 60)
    assert B.pn_bounds(B.stratum_data(full)) == (F(2, 11), F(3, 11)) == O.value_range(list(O.brute_tables(*full)), O.pn)
    assert B.pn_bounds(B.stratum_data(calm)) == (F(3, 4), 1) == O.value_range(list(O.brute_tables(*calm)), O.pn)
    mixed = B.counted_strata_bounds([full, calm])
    assert mixed == (F(11, 15) * F(2, 11) + F(4, 15) * F(3, 4), F(11, 15) * F(3, 11) + F(4, 15)) == (F(1, 3), F(7, 15))
    assert mixed == strata_truth([full, calm])
    assert E.daytype_effect((F(1, 3), F(2, 3)), mixed) == "enger_wechsel"
    kind, text = E.verdict_daytype_unknown((F(1, 3), F(2, 3)), mixed)
    assert "von „offen“ zu „höchstens die Hälfte“" in text and "[0,333; 0,667]" in text and "[0,333; 0,467]" in text
