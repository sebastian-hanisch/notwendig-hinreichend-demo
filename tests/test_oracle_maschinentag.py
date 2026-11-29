"""Orakel für den Maschinentag: Aufzählung aller Dauerfolgen gegen die Vorwärtsrechnung; Datenzahlen durch volle Aufzählung
über Tagestyp, Ausfall und Dauern; Übergang zum zweiten Stück der Reihe (gemeinsame Dauern in beiden Welten)."""

import itertools
from fractions import Fraction as F

import pytest

import nuh_bounds as B
import nuh_constants as C
import nuh_scenario as S

ARRIVE = {"ruhig": (0, 2, 4, 6, 8, 10), "voll": (0, 1, 3, 4, 6, 8)}      # bewusst noch einmal hingeschrieben
WEIGHTS = {1: F(3, 10), 2: F(5, 10), 3: F(2, 10)}


def last_job_late(day, durations, down, deadline):
    """Jeden Auftrag einzeln abarbeiten; der Stillstand liegt vor Auftrag 3."""
    free_at = 0
    for job, (arrival, work) in enumerate(zip(ARRIVE[day], durations), start=1):
        begin = free_at if free_at > arrival else arrival
        if job == 3:
            begin += down
        free_at = begin + work
    return free_at - ARRIVE[day][-1] > deadline


def sequences():
    for durations in itertools.product((1, 2, 3), repeat=6):
        weight = F(1)
        for d in durations:
            weight *= WEIGHTS[d]
        yield durations, weight


SEQUENCES = tuple(sequences())


def enumerated(day, down, deadline):
    return sum((w for durations, w in SEQUENCES if last_job_late(day, durations, down, deadline)), F(0))


@pytest.mark.parametrize("down", range(C.DOWN_MIN, C.DOWN_MAX + 1))
def test_randrisiken_aufzaehlung_gleich_vorwaertsrechnung(down):
    """16 Paare aus Stillstand und Frist, beide Tagestypen, beide Welten, exakt in Brüchen."""
    for deadline in range(C.DEADLINE_MIN, C.DEADLINE_MAX + 1):
        for day in ("ruhig", "voll"):
            without, with_ = S.p_late(day, 0, deadline), S.p_late(day, down, deadline)
            assert without == enumerated(day, 0, deadline) and with_ == enumerated(day, down, deadline)
            assert 0 < without < 1 and 0 < with_ <= 1
            assert with_ >= without                                        # der Ausfall senkt an keinem Tagestyp das Risiko


def test_nur_ein_randfall_hat_sicher_verspaetung():
    certain = [(down, deadline, day) for down in range(1, 5) for deadline in range(2, 6) for day in ("ruhig", "voll")
               if S.p_late(day, down, deadline) == 1]
    assert certain == [(4, 2, "voll")]


def test_datenzahlen_durch_volle_aufzaehlung_ueber_tagestyp_ausfall_und_dauern():
    """Voreinstellung: 30 % volle Tage, Ausfallraten 10 % und 60 %, Stillstand 2, Frist 3."""
    share = {"ruhig": F(7, 10), "voll": F(3, 10)}
    rate = {"ruhig": F(1, 10), "voll": F(6, 10)}
    cell = {(x, y): F(0) for x in (0, 1) for y in (0, 1)}
    p0 = p1 = F(0)
    for day in ("ruhig", "voll"):
        for durations, weight in SEQUENCES:
            late = {0: last_job_late(day, durations, 0, 3), 1: last_job_late(day, durations, 2, 3)}
            p0 += share[day] * weight * late[0]
            p1 += share[day] * weight * late[1]
            for x, chance in ((1, rate[day]), (0, 1 - rate[day])):
                cell[(x, int(late[x]))] += share[day] * chance * weight
    data = S.model_data(30, 10, 60, 2, 3)
    assert (data.a, data.b, data.c, data.d) == (cell[(1, 1)], cell[(1, 0)], cell[(0, 1)], cell[(0, 0)])
    assert (data.p0, data.p1) == (p0, p1)
    assert data.a + data.b + data.c + data.d == 1


def test_gleiche_raten_machen_den_ausfall_unabhaengig_vom_tagestyp():
    data = S.model_data(30, 30, 30, 2, 3)
    assert data.a / (data.a + data.b) == data.p1 and data.c / (data.c + data.d) == data.p0
    assert B.naive_bounds(data) == B.pn_bounds(data) == B.trial_case_bounds(data)


def test_uebergang_ruhiger_tag_auftrag_6_gemeinsame_dauern():
    """Übergang zum zweiten Stück der Reihe: ruhiger Tag, Auftrag 6, Stillstand 2, Frist 3. Mit derselben Dauer je Auftrag in beiden
    Welten ist der Anteil der notwendigen unter den verspäteten Ausfalltagen genau die untere Schranke (0,7205)."""
    q0, q1 = S.p_late("ruhig", 0, 3), S.p_late("ruhig", 2, 3)
    assert (round(float(q0), 4), round(float(q1), 4)) == (0.1696, 0.607)
    low, high = B.exo_bounds(q1, q0)
    assert high == 1 and int(low * 10000) == 7205 and round(float(low), 4) == 0.7205
    both = only_with = only_without = F(0)
    for durations, weight in SEQUENCES:
        without, with_ = last_job_late("ruhig", durations, 0, 3), last_job_late("ruhig", durations, 2, 3)
        both += weight * (without and with_)
        only_with += weight * (with_ and not without)
        only_without += weight * (without and not with_)
    assert only_without == 0 and only_with + both == q1
    assert only_with / (only_with + both) == low


def test_ein_zweiwertiger_zwischenschritt_vermittelt_nicht_vollstaendig():
    """Zwischenschritt M = 'Auftrag 6 beginnt mehr als eine Zeiteinheit nach seiner Ankunft' (ruhig, Stillstand 2, Frist 3):
    bei gleichem M hängt das Verspätungsrisiko noch am Ausfall."""
    mass = {(m, x): [F(0), F(0)] for m in (0, 1) for x in (0, 1)}
    for x, down in ((0, 0), (1, 2)):
        for durations, weight in SEQUENCES:
            free_at = 0
            for job, (arrival, work) in enumerate(zip(ARRIVE["ruhig"], durations), start=1):
                begin = max(free_at, arrival) + (down if job == 3 else 0)
                free_at = begin + work
            m = int(begin - ARRIVE["ruhig"][-1] > 1)
            mass[(m, x)][0] += weight
            mass[(m, x)][1] += weight * last_job_late("ruhig", durations, down, 3)
    risk = {k: round(float(late / total), 4) for k, (total, late) in mass.items()}
    assert (risk[(0, 0)], risk[(0, 1)], risk[(1, 0)], risk[(1, 1)]) == (0.0684, 0.1316, 0.7695, 0.8651)


def test_exogenitaet_gilt_je_tagestyp():
    data = S.model_data(30, 10, 60, 2, 3)
    for day in data.day_types:
        assert (day.p0, day.p1) == (S.p_late(day.name, 0, 3), S.p_late(day.name, 2, 3))
    strat = B.stratified_bounds(data)
    # dieselbe Rechnung aus den Zellen je Tagestyp (Beobachtung und Versuch je Typ, ohne Exogenität vorauszusetzen)
    parts = []
    for t in data.day_types:
        stratum = S.Data(a=t.rate * t.p1, b=t.rate * (1 - t.p1), c=(1 - t.rate) * t.p0, d=(1 - t.rate) * (1 - t.p0), p0=t.p0, p1=t.p1)
        parts.append((t.weight * t.rate * t.p1 / data.a, B.pn_bounds(stratum)))
    assert B.weighted_bounds(parts) == strat
    assert sum(w for w, _ in parts) == 1


def test_tagestyp_gegen_das_lineare_programm():
    """16 Zellen (Tagestyp, X, Y0, Y1): kleinster und größter Anteil notwendiger Ausfalltage."""
    from scipy.optimize import linprog
    data = S.model_data(30, 10, 60, 2, 3)
    cells = [(z, x, y0, y1) for z in ("ruhig", "voll") for x in (0, 1) for y0 in (0, 1) for y1 in (0, 1)]
    rows, rhs = [], []
    for t in data.day_types:
        for x in (0, 1):
            for y in (0, 1):
                chance = t.weight * (t.rate if x else 1 - t.rate) * ((t.p1 if x else t.p0) if y else 1 - (t.p1 if x else t.p0))
                rows.append([1.0 if (c[0] == t.name and c[1] == x and c[2 + x] == y) else 0.0 for c in cells])
                rhs.append(float(chance))
        for x, risk in ((0, t.p0), (1, t.p1)):
            rows.append([1.0 if (c[0] == t.name and c[2 + x] == 1) else 0.0 for c in cells])
            rhs.append(float(t.weight * risk))
    objective = [1.0 if c[1:] == (1, 0, 1) else 0.0 for c in cells]
    want = B.stratified_bounds(data)
    for sign, bound in ((1, want[0]), (-1, want[1])):
        res = linprog([sign * v for v in objective], A_eq=rows, b_eq=rhs, bounds=[(0, None)] * len(cells), method="highs")
        assert res.status == 0, res.message
        assert sign * res.fun / float(data.a) == pytest.approx(float(bound), abs=1e-8)
