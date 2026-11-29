"""Ausblendbare Regler (KEPT): Permalink und Preset legen ihren Wert nur in KEPT ab, nie im Zustand des Reglers. Sonst zeigt der Regler
später den Mindestwert, während die App mit dem gesetzten Wert rechnet (nur im echten Browser sichtbar; der Zustand ist hier die prüfbare
Invariante)."""

import pytest
from streamlit.testing.v1 import AppTest

import nuh_constants as C
import nuh_presets as P


def _load(root):
    import sys

    import streamlit as st
    sys.path.insert(0, root)
    import nuh_presets as P
    P.load_permalink_settings()
    st.session_state["stale"] = sorted(k for k in P.KEPT if k in st.session_state)
    st.session_state["kept"] = sorted(v for v in P.KEPT.values() if v in st.session_state)


def _preset(root, name):
    import sys

    import streamlit as st
    sys.path.insert(0, root)
    import nuh_presets as P
    P.apply_preset(name)
    st.session_state["stale"] = sorted(k for k in P.KEPT if k in st.session_state)
    keys = [P.PRESET_KEYS[k] for k in P.C.PRESETS[name] if P.PRESET_KEYS[k] in P.KEPT]
    st.session_state["expected"] = {k: P.C.PRESETS[name][f] for f, k in P.PRESET_KEYS.items() if f in P.C.PRESETS[name] and k in P.KEPT}
    for key in keys:
        P.seed_widget(key)
    st.session_state["seeded"] = {k: st.session_state[k] for k in keys}


ROOT = str(__import__("pathlib").Path(__file__).resolve().parent.parent)


def test_permalink_writes_only_kept_for_hidden_widgets():
    at = AppTest.from_function(_load, args=(ROOT,))
    for state_key, spec in P.SETTING_SPECS.items():
        if state_key in P.KEPT:
            at.query_params[spec.url_param] = "1" if spec.default is False else str(spec.default)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["stale"] == []
    assert at.session_state["kept"] == sorted(P.KEPT.values())


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_writes_only_kept_for_hidden_widgets_and_seed_widget_restores_them(name):
    at = AppTest.from_function(_preset, args=(ROOT, name))
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["stale"] == []
    assert at.session_state["seeded"] == at.session_state["expected"]
    assert len(at.session_state["seeded"]) == 6                        # fünf Regler der Quelle und das Kästchen
