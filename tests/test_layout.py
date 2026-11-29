"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben, kein Zufalls-Knopf.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht Datenquelle, Regler der gezeigten Quelle und das Kästchen). Die Tests stellen
sicher, dass jeder Regler der Seitenleiste in SETTING_SPECS steht und dass jede Änderung die Hervorhebung aufhebt."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import nuh_constants as C
import nuh_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
MODEL_DEFAULT = "Maschinentag (Voreinstellung)"
OWN_DEFAULT = "Hundert Tage"


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _markiert(at) -> list:
    return [n for n, typ in _typen(at).items() if typ == "primary"]


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button] == list(C.PRESETS)            # nur die Presets, kein Zufalls-Knopf
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_kein_zufalls_knopf_und_kein_zufalls_seed():
    at = _app()
    assert not [b for b in at.button if "🎲" in b.label]
    assert not at.number_input
    assert any("keinen Zufalls-Seed" in c.value for c in at.caption)


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value == "🔍 Notwendig oder hinreichend: Lag es am Ausfall?"


def test_leitfrage_wortgleich_und_stand_am_ende_der_einleitung():
    at = _app()
    line = "Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl?"
    assert any(line in m.value and "Auf dieser Seite geht es um die **Daten**." in m.value for m in at.main.markdown)


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert _markiert(_app()) == [MODEL_DEFAULT] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert _markiert(at) == [name]
    at.run()
    assert _markiert(at) == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    for preset in (MODEL_DEFAULT, OWN_DEFAULT):
        at = _app()
        at.sidebar.button(key=f"preset_{preset}").click().run()
        keys = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
        assert keys and not keys - set(P.SETTING_SPECS), sorted(keys - set(P.SETTING_SPECS))
        assert keys == {"source_radio", *P.GROUPS[C.PRESETS[preset]["source"]]}


@pytest.mark.parametrize("source, state_key", [(s, k) for s, keys in P.GROUPS.items() for k in keys])
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(source, state_key):
    preset = MODEL_DEFAULT if source == C.SOURCE_MODEL else OWN_DEFAULT
    at = _app()
    at.sidebar.button(key=f"preset_{preset}").click().run()
    spec = P.SETTING_SPECS[state_key]
    slider = at.sidebar.slider(key=state_key)
    slider.set_value(spec.hi if slider.value != spec.hi else spec.lo).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert _markiert(at) == []
    at.sidebar.button(key=f"preset_{preset}").click().run()
    assert _markiert(at) == [preset]


def test_wechsel_der_datenquelle_und_das_kaestchen_aendern_die_hervorhebung():
    at = _app()
    at.sidebar.radio(key="source_radio").set_value(C.SOURCE_OWN).run()
    assert _markiert(at) == [OWN_DEFAULT]                                 # eigene Zahlen starten mit den hundert Tagen
    at.checkbox(key="mono_checkbox").check().run()
    assert _markiert(at) == []                                           # mit Kästchen entspricht kein Preset mehr


def test_reihenfolge_der_abschnitte_und_pdf_unter_der_kernfrage():
    at = _app()
    heads = [m.value for m in at.main.markdown if m.value.startswith("## ")] + []
    subs = [s.value for s in at.subheader]
    assert heads == ["## ❓ Kernfrage: Lag es am Ausfall?"]
    assert [s.split(":")[0] for s in subs] == ["🔬 Experiment 1", "🔬 Experiment 2", "🔬 Experiment 3", "🔬 Experiment 4",
                                               "🚧 Wo die Annahmen enden"]
    assert [e.label for e in at.expander] == ["💬 In einfachen Worten", "So funktioniert die Rechnung", "📐 Mathematische Formulierung"]
