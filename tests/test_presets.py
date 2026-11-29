"""Presets: vollständig, Werte innerhalb der Reglergrenzen und auf der Schrittweite, Voreinstellung gleich Standard, erwartete Fälle."""

import pytest

import nuh_constants as C
import nuh_evaluation as E
import nuh_presets as P
import nuh_scenario as S

CASES = {
    "Maschinentag (Voreinstellung)": "ja", "Gleiche Ausfallraten": "ja", "Kurze Frist": "nein", "Hundert Tage": "offen",
    "Am Rand: PN = 1": "punkt_rand", "Monotonie widerlegt": "nein", "Versuchs-RR 2,5, PN höchstens 0,4": "nein",
    "Der Versuch engt nichts ein": "ohne_wirkung",
}


def settings_of(name):
    return S.Settings(**C.PRESETS[name])


def test_acht_presets_mit_hilfetext():
    assert len(C.PRESETS) == 8 and set(C.PRESET_HELP) == set(C.PRESETS) == set(CASES)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_werte_innerhalb_der_grenzen_und_auf_der_schrittweite(name):
    preset = C.PRESETS[name]
    expected_keys = {"source", "mono", *(k for k, v in P.PRESET_KEYS.items() if v in P.GROUPS[preset["source"]])}
    assert set(preset) == expected_keys
    for key, value in preset.items():
        spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
        if spec.lo is not None:
            assert P.clamp_and_snap(spec, value) == value, (name, key)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_zeigt_den_erwarteten_fall(name):
    assert E.main_case(E.analyse(settings_of(name))) == CASES[name]


def test_voreinstellung_ist_der_standard():
    first = C.PRESETS[next(iter(C.PRESETS))]
    for key, value in first.items():
        assert value == P.SETTING_SPECS[P.PRESET_KEYS[key]].default
    assert settings_of("Maschinentag (Voreinstellung)") == S.Settings()


def test_eigene_standardzahlen_sind_die_hundert_tage():
    assert C.PRESETS["Hundert Tage"] == {"source": "eigen", "x": 20, "x_late": 15, "nx_late": 20, "exp0": 30, "exp1": 60, "mono": False}
    assert all(P.SETTING_SPECS[P.PRESET_KEYS[k]].default == v for k, v in C.PRESETS["Hundert Tage"].items() if k not in ("source", "mono"))


def test_preset_mit_kaestchen_nur_bei_monotonie_widerlegt():
    assert [n for n, p in C.PRESETS.items() if p["mono"]] == ["Monotonie widerlegt"]


def test_permalink_einrasten():
    spec = P.SETTING_SPECS["calm_slider"]
    assert [P.clamp_and_snap(spec, v) for v in (-10, 7, 8, 96, 1000)] == [5, 5, 10, 95, 95]
    share = P.SETTING_SPECS["share_slider"]
    assert [P.clamp_and_snap(share, v) for v in (0, 14, 16, 95)] == [10, 10, 20, 90]
