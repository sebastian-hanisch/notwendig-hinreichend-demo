"""Permalink (Begrenzen und Einrasten), Presets und der Zustand ausblendbarer Regler (KEPT-Muster).

Die Seite hat keinen Zufall, deshalb auch keinen Zufalls-Seed und keinen Zufalls-Knopf."""

from dataclasses import dataclass
from typing import Callable

import streamlit as st

import nuh_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: Callable
    default: object
    lo: int | None = None
    hi: int | None = None
    step: int = 1


def _source(value):
    value = str(value)
    if value not in C.SOURCES:
        raise ValueError(value)
    return value


def _flag(value):
    text = str(value).lower()
    if text in ("1", "true"):
        return True
    if text in ("0", "false"):
        return False
    raise ValueError(value)


SETTING_SPECS = {
    "source_radio": SettingSpec("quelle", _source, C.SOURCE_MODEL),
    "share_slider": SettingSpec("voll", int, C.DEFAULT_SHARE, C.SHARE_MIN, C.SHARE_MAX, C.SHARE_STEP),
    "calm_slider": SettingSpec("rr", int, C.DEFAULT_RATE_CALM, C.RATE_MIN, C.RATE_MAX, C.RATE_STEP),
    "full_slider": SettingSpec("rv", int, C.DEFAULT_RATE_FULL, C.RATE_MIN, C.RATE_MAX, C.RATE_STEP),
    "down_slider": SettingSpec("still", int, C.DEFAULT_DOWN, C.DOWN_MIN, C.DOWN_MAX),
    "deadline_slider": SettingSpec("frist", int, C.DEFAULT_DEADLINE, C.DEADLINE_MIN, C.DEADLINE_MAX),
    "x_slider": SettingSpec("x", int, C.DEFAULT_X, C.OWN_MIN, C.OWN_MAX),
    "xlate_slider": SettingSpec("xs", int, C.DEFAULT_X_LATE, C.OWN_MIN, C.OWN_MAX),
    "nxlate_slider": SettingSpec("ns", int, C.DEFAULT_NX_LATE, C.OWN_MIN, C.OWN_MAX),
    "exp0_slider": SettingSpec("p0", int, C.DEFAULT_EXP0, C.OWN_MIN, C.OWN_MAX),
    "exp1_slider": SettingSpec("p1", int, C.DEFAULT_EXP1, C.OWN_MIN, C.OWN_MAX),
    "mono_checkbox": SettingSpec("mono", _flag, False),
}
PRESET_KEYS = {
    "source": "source_radio", "share": "share_slider", "rate_calm": "calm_slider", "rate_full": "full_slider", "down": "down_slider",
    "deadline": "deadline_slider", "x": "x_slider", "x_late": "xlate_slider", "nx_late": "nxlate_slider", "exp0": "exp0_slider",
    "exp1": "exp1_slider", "mono": "mono_checkbox",
}
GROUPS = {
    C.SOURCE_MODEL: ("share_slider", "calm_slider", "full_slider", "down_slider", "deadline_slider"),
    C.SOURCE_OWN: ("x_slider", "xlate_slider", "nxlate_slider", "exp0_slider", "exp1_slider"),
}
# Ausblendbare Regler: Streamlit löscht ihren Zustand, sobald sie nicht gezeichnet werden. Der letzte Wert bleibt hier erhalten.
KEPT = {key: f"_kept_{key}" for key in (*GROUPS[C.SOURCE_MODEL], *GROUPS[C.SOURCE_OWN], "mono_checkbox")}


def current(state_key):
    """Der geltende Wert eines Reglers: Zustand, sonst der behaltene Wert, sonst der Standard."""
    default = SETTING_SPECS[state_key].default
    return st.session_state.get(state_key, st.session_state.get(KEPT.get(state_key), default))


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in KEPT and state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key):
    """Unmittelbar vor dem Zeichnen eines ausblendbaren Reglers: fehlt sein Zustand, kommt der behaltene (oder der Standard-) Wert."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def keep(state_key):
    """Nach dem Zeichnen: den Wert für spätere Läufe ohne diesen Regler merken."""
    st.session_state[KEPT[state_key]] = st.session_state[state_key]


def stash_kept_widget_state():
    """Permalink und Preset legen den Wert eines ausblendbaren Reglers nur in KEPT ab."""
    for state_key, kept in KEPT.items():
        if state_key in st.session_state:
            st.session_state[kept] = st.session_state.pop(state_key)


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def clamp_and_snap(spec: SettingSpec, value):
    """Auf die Reglergrenzen begrenzen und auf die Schrittweite einrasten."""
    if spec.lo is None:
        return value
    value = min(spec.hi, max(spec.lo, value))
    return int(spec.lo + round((value - spec.lo) / spec.step) * spec.step)


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = clamp_and_snap(spec, spec.caster(qp[spec.url_param]))
            except (ValueError, TypeError, OverflowError):
                continue
            st.session_state[state_key] = value
    stash_kept_widget_state()
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; Parameter nicht genannter Regler werden aus der Adresszeile entfernt."""
    try:
        for state_key, spec in SETTING_SPECS.items():
            if state_key in values:
                value = values[state_key]
                st.query_params[spec.url_param] = str(int(value)) if isinstance(value, bool) else str(value)
            elif spec.url_param in st.query_params:
                del st.query_params[spec.url_param]
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]
    stash_kept_widget_state()


def preset_matches(preset: dict) -> bool:
    """Verglichen werden die Datenquelle, die Regler der gezeigten Quelle und das Kästchen; die Regler der anderen Quelle sind unsichtbar."""
    if current("source_radio") != preset["source"]:
        return False
    keys = (*GROUPS[preset["source"]], "mono_checkbox")
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    return all(current(k) == preset.get(preset_key_of[k], SETTING_SPECS[k].default) for k in keys)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    return next((name for name, preset in C.PRESETS.items() if preset_matches(preset)), None)


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )
