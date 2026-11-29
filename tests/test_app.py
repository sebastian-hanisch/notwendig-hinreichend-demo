"""AppTest über alle Presets und die Reglerränder beider Datenquellen, die Experiment-Regler, Permalink, Anzeigen und Texte."""

import itertools
import os
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import nuh_bounds as B
import nuh_constants as C
import nuh_evaluation as E
import nuh_presets as P

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
OWN = "Hundert Tage"


def fresh(query=None) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for key, value in (query or {}).items():
        at.query_params[key] = value
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def preset(at, name) -> AppTest:
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def texts(at) -> str:
    parts = [e.value for kind in ("success", "info", "warning", "markdown", "caption") for e in getattr(at, kind)]
    return "\n".join(parts)


def value_of(metric) -> str:
    return metric.value


EXPECTED = {
    "Maschinentag (Voreinstellung)": ("mindestens 50,64 %", ("0,5064", "0,7398", "ja (knapp)")),
    "Gleiche Ausfallraten": ("mindestens 61,5 %", ("0,615", "1", "ja")),
    "Kurze Frist": ("höchstens 36,3 %", ("0,292", "0,363", "nein")),
    "Hundert Tage": ("**Offen:**", ("0,333", "0,667", "offen")),
    "Am Rand: PN = 1": ("**PN = 1**, also mehr als die Hälfte", ("1", "1", "ja")),
    "Monotonie widerlegt": ("höchstens 13,4 %", ("0", "0,134", "nein")),
    "Versuchs-RR 2,5, PN höchstens 0,4": ("höchstens 40,0 %", ("0,066", "0,400", "nein")),
    "Der Versuch engt nichts ein": ("**Der Versuch engt hier nichts ein:**", ("0", "1", "offen")),
}


def test_erwartungen_decken_alle_presets():
    assert list(EXPECTED) == list(C.PRESETS)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_sein_verdikt_und_seine_kennzahlen(name):
    at = preset(fresh(), name)
    fragment, metrics = EXPECTED[name]
    assert fragment in texts(at), name
    assert tuple(m.value for m in at.metric) == metrics
    assert [m.label for m in at.metric] == ["PN mindestens", "PN höchstens", "Mehr als die Hälfte?"]
    assert len(at.get("download_button")) == 1


def test_voreinstellung_meldet_knapp_und_naiv_ueberlappt_und_tagestyp_ist_enger():
    at = fresh()
    all_text = texts(at)
    assert "**Knapp:** Die untere Schranke liegt nur 0,0064 von 1/2 entfernt." in all_text
    assert "Die Fehlrechnung ergibt [0,7276; 0,9610]. Sie **überlappt**" in all_text
    assert "Mit dem Tagestyp wird das Intervall **enger** ([0,5064; 0,7398] wird [0,5064; 0,6626]), das Urteil bleibt gleich" in all_text
    assert "| ruhig | 0,1696 | 0,6070 | 3,58 | [0,7205; 1] |" in all_text
    assert "| voll | 0,4899 | 0,8901 | 1,82 | [0,4496; 0,5731] |" in all_text


def test_kurze_frist_naiv_liegt_ganz_daneben_und_urteil_anders():
    all_text = texts(preset(fresh(), "Kurze Frist"))
    assert "[0,458; 0,529]. Sie **liegt ganz daneben**" in all_text
    assert "Urteil anders (Fehlrechnung: offen, richtig: höchstens die Hälfte)" in all_text


def test_gleiche_ausfallraten_naiv_gleich_und_drei_verhaeltnisse_gleich():
    all_text = texts(preset(fresh(), "Gleiche Ausfallraten"))
    assert "Die Fehlrechnung ist hier **gleich** der richtigen Rechnung, [0,615; 1]" in all_text
    assert "Die drei Verhältnisse sind gleich." in all_text


def test_monotonie_widerlegt_und_kaestchen_gesetzt():
    at = preset(fresh(), "Monotonie widerlegt")
    assert at.checkbox(key="mono_checkbox").value is True
    all_text = texts(at)
    assert "**Die Zahlen widerlegen die Annahme.**" in all_text
    assert "Mindestens 3,0 % aller Tage" in all_text


def test_kaestchen_wirkt_nur_auf_experiment_1():
    at = preset(fresh(), OWN)
    before = (tuple(m.value for m in at.metric), [s.value for s in at.success], [i.value for i in at.info if "Aufteilung" in i.value])
    at.checkbox(key="mono_checkbox").check().run()
    assert not at.exception
    after = (tuple(m.value for m in at.metric), [s.value for s in at.success], [i.value for i in at.info if "Aufteilung" in i.value])
    assert before == after
    assert "Mit der Annahme **PN ≈ 0,333**. Die Zahlen sind mit ihr verträglich, beweisen sie aber nicht." in texts(at)


def test_pn_punkt_steht_in_den_kennzahlen_nicht_als_spanne():
    at = fresh({"quelle": "eigen", "x": "31", "xs": "31", "ns": "56", "p0": "79", "p1": "58"})
    assert tuple(m.value for m in at.metric) == ("≈ 0,258", "≈ 0,258", "nein")
    all_text = texts(at)
    assert "Als Bruch: 8/31." in all_text and "0,259" not in all_text
    assert "ein PN-Punkt, der sich mit den gezeigten Stellen nur gerundet schreiben lässt, steht mit ≈." in all_text


def test_experiment_2_im_modell_nennt_den_tagestyp_und_eigene_zahlen_nicht():
    note = "Liegen die Daten je Tagestyp vor (Experiment 4), können obere Aufteilungen wegfallen."
    assert note in texts(fresh())
    assert note not in texts(preset(fresh(), OWN))


def test_rang_1_unvertraeglich_zeigt_nur_den_satz():
    at = preset(fresh(), OWN)
    at.sidebar.slider(key="exp0_slider").set_value(19).run()
    assert not at.exception
    warnings = [w.value for w in at.warning]
    sentence = "Keine Typentabelle erzeugt Beobachtung und Versuch zugleich. PN wird nicht berechnet."
    assert len(warnings) == 4 and all(w.startswith(sentence) for w in warnings)            # Kernfrage und Experimente 1 bis 3
    assert "ohne Ausfall 20 bis 40 späte und mit Ausfall 15 bis 95 späte" in warnings[0]
    assert not at.metric and not at.checkbox and not at.success
    assert [i.value for i in at.info] == ["Für eigene Zahlen gibt es keinen Tagestyp."]


def test_rang_2_kein_verspaeteter_ausfalltag_und_unpassende_eingabe():
    at = preset(fresh(), OWN)
    at.sidebar.slider(key="xlate_slider").set_value(0).run()
    assert not at.exception
    assert [w.value for w in at.warning] == ["Es gibt keinen verspäteten Ausfalltag. PN ist nicht definiert."] * 4
    at.sidebar.slider(key="xlate_slider").set_value(30).run()              # 30 spät von 20 Ausfalltagen
    assert not at.exception
    assert all(w.value.startswith("Die Eingabe passt nicht zusammen. Von 20 Ausfalltagen können nicht 30 spät sein.") for w in at.warning)
    assert len(at.warning) == 4 and not at.metric
    assert len(at.get("download_button")) == 1                              # auch der Bericht dazu ist ladbar


def test_experiment_2_regler_aendert_nur_pn_und_die_zeile_der_ausfalltage():
    at = preset(fresh(), OWN)
    key = "overlap_own_5_10"
    seen = []
    for value in range(5, 11):
        at.slider(key=key).set_value(value).run()
        assert not at.exception
        all_text = texts(at)
        assert "Keine der sechs Zahlen ändert sich" in all_text
        assert "Unter ihnen erzwingen die Zahlen keinen Tag" in all_text
        assert "| Ausfall spät (a) | 15 | 15 | unverändert |" in all_text and "geändert |" not in all_text.replace("unverändert |", "")
        seen.append(re.search(r"In dieser Aufteilung ist \*\*PN [=≈] ([\d,]+)\*\*", all_text).group(1))
    assert seen == ["0,667", "0,600", "0,533", "0,467", "0,400", "0,333"]
    at.slider(key=key).set_value(10).run()
    assert "An keinem Ausfalltag" in texts(at)


def test_experiment_2_im_modell_von_rand_zu_rand():
    at = fresh()
    for value, expected in ((0, "0,740"), (100, "0,506")):
        at.slider(key="overlap_model_slider").set_value(value).run()
        assert not at.exception
        assert f"**PN ≈ {expected}**" in texts(at)


def test_experiment_2_ohne_spielraum_hat_keinen_regler():
    at = preset(fresh(), "Am Rand: PN = 1")
    assert not [s for s in at.slider if s.key.startswith("overlap")]
    assert "Für die Ausfalltage lassen die Zahlen nur diese Aufteilung zu" in texts(at)


@pytest.mark.parametrize("choice", E.DAY_CHOICES)
def test_experiment_4_auswahl(choice):
    at = fresh()
    at.selectbox(key="daytype_select").set_value(choice).run()
    assert not at.exception
    all_text = texts(at)
    if choice == "unbekannt":
        assert "Mit dem Tagestyp wird das Intervall" in all_text
    else:
        assert "**Das ist eine andere Frage:**" in all_text
    assert ("[0,7205; 1]: mehr als die Hälfte" in all_text) == (choice == "ruhig")


@pytest.mark.parametrize("source", C.SOURCES)
def test_jeder_regler_am_minimum_und_maximum(source):
    start = fresh() if source == C.SOURCE_MODEL else preset(fresh(), OWN)
    keys = [s.key for s in start.sidebar.slider]
    assert keys == list(P.GROUPS[source])
    for key, edge in itertools.product(keys, ("lo", "hi")):
        at = fresh() if source == C.SOURCE_MODEL else preset(fresh(), OWN)
        at.sidebar.slider(key=key).set_value(getattr(P.SETTING_SPECS[key], edge)).run()
        assert not at.exception, (key, edge, [str(e) for e in at.exception])
        if source == C.SOURCE_MODEL:
            assert len(at.metric) == 3


CORNERS = list(itertools.product(*(P.bounds(k) for k in P.GROUPS[C.SOURCE_MODEL])))


@pytest.mark.parametrize("corner", CORNERS, ids=["-".join(map(str, c)) for c in CORNERS])
def test_alle_ecken_des_maschinentags(corner):
    """Alle 32 Ecken der fünf Modellregler: kein Fehler, immer berechnet."""
    query = {P.SETTING_SPECS[k].url_param: str(v) for k, v in zip(P.GROUPS[C.SOURCE_MODEL], corner)}
    at = fresh(query)
    assert len(at.metric) == 3 and [s.value for s in at.sidebar.slider] == list(corner)


@pytest.mark.parametrize("x, xs, ns, p0, p1", [(100, 100, 0, 100, 100), (100, 60, 0, 30, 60), (1, 1, 99, 99, 100), (0, 0, 0, 0, 0),
                                               (100, 100, 0, 0, 100), (1, 1, 0, 0, 1), (50, 50, 50, 50, 100), (99, 1, 1, 1, 100)])
def test_eigene_zahlen_an_den_ecken(x, xs, ns, p0, p1):
    at = fresh({"quelle": "eigen", "x": str(x), "xs": str(xs), "ns": str(ns), "p0": str(p0), "p1": str(p1)})
    assert [s.value for s in at.sidebar.slider] == [x, xs, ns, p0, p1]


def test_permalink_uebernimmt_begrenzt_und_rastet_ein():
    at = fresh({"voll": "999", "rr": "7", "rv": "-3", "still": "abc", "frist": "4", "mono": "1"})
    values = {s.key: s.value for s in at.sidebar.slider}
    assert values == {"share_slider": 90, "calm_slider": 5, "full_slider": 5, "down_slider": 2, "deadline_slider": 4}
    assert at.checkbox(key="mono_checkbox").value is True
    own = fresh({"quelle": "eigen", "p0": "38", "mono": "true"})
    assert {s.key: s.value for s in own.sidebar.slider}["exp0_slider"] == 38
    assert own.checkbox(key="mono_checkbox").value is True
    assert "**Die Zahlen widerlegen die Annahme.**" in texts(own)
    assert [b.label for b in own.sidebar.button if b.proto.type == "primary"] == ["Monotonie widerlegt"]


def test_permalink_spiegelt_die_einstellung():
    at = preset(fresh(), "Kurze Frist")
    params = {k: v[0] if isinstance(v, list) else v for k, v in at.query_params.items()}
    assert params == {"quelle": "modell", "voll": "30", "rr": "10", "rv": "60", "still": "2", "frist": "2", "mono": "0"}
    preset(at, OWN)
    params = {k: v[0] if isinstance(v, list) else v for k, v in at.query_params.items()}
    assert params == {"quelle": "eigen", "x": "20", "xs": "15", "ns": "20", "p0": "30", "p1": "60", "mono": "0"}


def test_regler_der_anderen_quelle_behaelt_seinen_wert():
    at = fresh()
    at.sidebar.slider(key="share_slider").set_value(80).run()
    at.sidebar.radio(key="source_radio").set_value(C.SOURCE_OWN).run()
    at.sidebar.slider(key="exp0_slider").set_value(25).run()
    at.sidebar.radio(key="source_radio").set_value(C.SOURCE_MODEL).run()
    assert at.sidebar.slider(key="share_slider").value == 80
    at.sidebar.radio(key="source_radio").set_value(C.SOURCE_OWN).run()
    assert at.sidebar.slider(key="exp0_slider").value == 25 and not at.exception


def test_kaestchen_bleibt_ueber_einen_blockierten_lauf_erhalten():
    at = preset(fresh(), OWN)
    at.checkbox(key="mono_checkbox").check().run()
    at.sidebar.slider(key="exp0_slider").set_value(19).run()
    assert not at.checkbox
    at.sidebar.slider(key="exp0_slider").set_value(30).run()
    assert at.checkbox(key="mono_checkbox").value is True


FORBIDDEN_WORDS = ("Schuld", "trägt", "tragen", "Phase 0", "Vormessung", "Korrekturrunde", "Prüfer", "TODO", "Saatwert")


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_keine_planungswoerter_und_keine_gedankenstriche_im_fliesstext(name):
    at = preset(fresh(), name)
    visible = [e.value for kind in ("success", "info", "warning", "markdown", "caption") for e in getattr(at.main, kind)]
    for text in visible:
        for word in FORBIDDEN_WORDS:
            assert word not in text, (word, text[:120])
    prose = [t for t in visible if "Diese Demo ist Teil des Portfolios" not in t]
    assert not [t for t in prose if " – " in t or "—" in t]


def test_andere_stuecke_ohne_link():
    at = fresh()
    all_text = texts(at)
    assert "Damit beschäftigt sich das zweite Stück der Reihe." in all_text
    links = set(re.findall(r"\]\((https?://[^)]+)\)", all_text))
    assert links == {
        "https://sebastianhanisch.net", "https://sebastianhanisch.net/ueber-mich.html", "https://sebastianhanisch.net/konzepte-ursachenzuschreibung.html",
        "https://sebastianhanisch-identifizierbarkeit-demo.streamlit.app/",
        "https://sebastianhanisch-sensitivitaet-demo.streamlit.app/",
        # Erklärseite aus dem erzeugten Block; live erst nach dem Upload der Website
        "https://sebastianhanisch.net/lag-es-am-ausfall-erklaert.html",
        "https://sebastianhanisch.net/lag-es-am-ausfall-erklaert.html#fachleute",
    }


def test_formelbloecke_stehen_einzeln():
    at = fresh()
    blocks = [m.value for m in at.markdown if m.value.startswith("$$")]
    assert len(blocks) >= 10
    for block in blocks:
        assert block.count("$$") == 2 and "%" not in block


def test_hundert_tage_im_erklaerblock_sind_eigene_zahlen():
    at = fresh()
    all_text = texts(at)
    assert "eigene, runde Zahlen und **nicht** der gerundete Maschinentag" in all_text
    assert "**Kleinste Überschneidung: 5 Karten**, PN = 2/3" in all_text
    assert "**Größte Überschneidung: 10 Karten**, PN = 1/3" in all_text


def test_urteil_ist_nie_aus_gerundeten_zahlen():
    """Die Kennzahl 'Mehr als die Hälfte?' folgt dem Urteil auf den Brüchen."""
    at = fresh()
    assert at.metric[2].value.startswith("ja")
    assert B.judgement(E.analyse(E.S.Settings()).bounds) == B.JA
