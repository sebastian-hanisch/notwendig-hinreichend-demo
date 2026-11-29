"""Notwendig oder hinreichend: Lag es am Ausfall? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Erstes Stück der Reihe zur Ursachenzuschreibung. Alle Modelle und Zahlen sind ausgedacht. Die Seite rechnet exakt in Brüchen.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import nuh_bounds as B
import nuh_constants as C
import nuh_evaluation as E
import nuh_format as F
import nuh_layout as L
import nuh_pdf_export as PDF
import nuh_presets as P
import nuh_scenario as S
import nuh_tables as T
import nuh_texts as TX
import nuh_visualization as V

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Notwendig oder hinreichend – Sebastian Hanisch", layout="wide")


def show(verdict):
    """Verdikt (Art, Text) anzeigen; None zeigt nichts."""
    if verdict is not None:
        kind, text = verdict
        getattr(st, kind)(text)


def chart(figure, key):
    st.plotly_chart(figure, width="stretch", key=key, config={"displayModeBar": False})


def amount(value, is_model):
    """Zelle einer Datentafel: im Modell Anteil in Prozent, bei eigenen Zahlen ganze Tage."""
    return f"{F.percent(value, 2)} %" if is_model else F.days(value)


def observation_table(d, is_model):
    cells = [
        ("mit Ausfall", d.a, d.b, d.a + d.b),
        ("ohne Ausfall", d.c, d.d, d.c + d.d),
        ("zusammen", d.a + d.c, d.b + d.d, d.a + d.b + d.c + d.d),
    ]
    lines = ["| Beobachtung | spät | pünktlich | zusammen |", "|---|---:|---:|---:|"]
    lines += [f"| {name} | " + " | ".join(amount(v, is_model) for v in values) + " |" for name, *values in cells]
    return "\n".join(lines)


def trial_table(d, is_model):
    unit = "Anteil spät" if is_model else "späte Tage von 100"
    return "\n".join([
        f"| Versuch (Ausfall zugeteilt) | {unit} |", "|---|---:|",
        f"| ohne Ausfall (verhindert), p0 | {amount(d.p0, is_model)} |",
        f"| mit Ausfall (erzwungen), p1 | {amount(d.p1, is_model)} |",
    ])


def own_slider(key, label, help_text, **kwargs):
    """Ausblendbarer Regler: Zustand vor dem Zeichnen herstellen, danach merken (siehe nuh_presets.KEPT)."""
    P.seed_widget(key)
    lo, hi = P.bounds(key)
    value = st.slider(label, lo, hi, step=P.SETTING_SPECS[key].step, key=key, help=help_text, **kwargs)
    P.keep(key)
    return int(value)


# --- Kopf ----------------------------------------------------------------------------------------------------------------------------------

st.html(L.kopf_css(L.dunkles_design()))
with st.container(key="kopf"):
    st.title("🔍 Notwendig oder hinreichend: Lag es am Ausfall?")
st.markdown(TX.INTRO)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/lag-es-am-ausfall-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Auftrag ist zu spät, und an dem Tag ist die Maschine ausgefallen. War der Ausfall **notwendig**, wäre der Auftrag also ohne ihn pünktlich gewesen? Denselben Tag ohne Ausfall hat niemand gesehen. Deshalb fragt die Demo nach einem Anteil: Wie viele der verspäteten Ausfalltage wären ohne Ausfall pünktlich gewesen?

**Zuschauen allein** legt darüber ohne weiteres Wissen und ohne zusätzliche Annahme nichts fest. Kommt ein **Versuch** an derselben Grundgesamtheit hinzu, der den Ausfall an zufälligen Tagen verhindert, bleibt im Allgemeinen ein **Bereich** möglicher Anteile. Er kann eng sein, zu einem Punkt werden oder weiterhin alles zulassen. Alle Zahlen sind ausgedacht und gelten als genau, ohne Zufallsschwankung. Über echte Fälle sagen sie nichts.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/lag-es-am-ausfall-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.markdown(TX.GUIDING_LINE)
st.caption(TX.FICTION_NOTE)

with st.expander("So funktioniert die Rechnung", expanded=True):
    st.markdown(TX.HOW_INTRO)
    st.markdown(TX.HOW_STEPS)
    hundred = S.own_data(C.DEFAULT_X, C.DEFAULT_X_LATE, C.DEFAULT_NX_LATE, C.DEFAULT_EXP0, C.DEFAULT_EXP1)
    columns = st.columns(2)
    for column, overlap, label, key in zip(columns, T.overlap_range(hundred), ("kleinste", "größte"), ("how_low", "how_high")):
        table = T.type_table(hundred, overlap)
        counts = [int(share * C.DEFAULT_X) for share in T.exposed_shares(table)]
        with column:
            st.markdown(f"**{label.capitalize()} Überschneidung: {int(overlap * C.DAYS)} Karten**, PN = {F.fraction_text(T.pn_of(table))}")
            chart(V.build_cards(list(zip((C.CARD_BOTH, C.CARD_NEEDED, C.CARD_HELPED, C.CARD_NEVER), counts))), key)
    st.caption(" · ".join(f"{sign} {name}" for _, sign, name in (C.CARD_BOTH, C.CARD_NEEDED, C.CARD_HELPED, C.CARD_NEVER)))

st.caption("🔗 Die Adresszeile oben spiegelt die Einstellungen der Seitenleiste und das Kästchen aus Experiment 1 wider; zum Teilen eines "
           "Szenarios einfach kopieren. Die Wahl in den Experimenten 2 und 4 steht nicht darin.")

P.load_permalink_settings()
P.init_session_state_defaults()

# --- Seitenleiste ----------------------------------------------------------------------------------------------------------------------------

with st.sidebar:
    P.sidebar_presets()
    st.header("⚙️ Einstellungen")
    st.markdown("**Daten**")
    source = st.radio("Datenquelle", C.SOURCES, format_func=C.SOURCE_LABELS.get, key="source_radio",
                      help="Maschinentag: Anteile aus einem Warteschlangenmodell. Eigene Zahlen: ganze Tage je 100.")
    values = {"source_radio": source}
    if source == C.SOURCE_MODEL:
        st.markdown("**Maschinentag**")
        values["share_slider"] = own_slider("share_slider", "Anteil voller Tage (%)", "Anteil der Tage mit dicht folgenden Aufträgen.")
        values["calm_slider"] = own_slider("calm_slider", "Ausfallrate an ruhigen Tagen (%)", "Anteil der ruhigen Tage mit Ausfall.")
        values["full_slider"] = own_slider("full_slider", "Ausfallrate an vollen Tagen (%)", "Anteil der vollen Tage mit Ausfall.")
        values["down_slider"] = own_slider("down_slider", "Stillstand beim Ausfall (Zeiteinheiten)",
                                           "So lange steht die Maschine vor dem dritten Auftrag.")
        values["deadline_slider"] = own_slider("deadline_slider", "Frist für Auftrag 6 (Zeiteinheiten)",
                                               "Zu spät: Die Durchlaufzeit des sechsten Auftrags ist größer als die Frist.")
    else:
        st.markdown("**Beobachtung (Tage je 100)**")
        values["x_slider"] = own_slider("x_slider", "Ausfalltage", "So viele der 100 Tage hatten einen Ausfall.")
        values["xlate_slider"] = own_slider("xlate_slider", "Ausfalltage mit spätem Auftrag", "Höchstens so viele wie Ausfalltage.")
        values["nxlate_slider"] = own_slider("nxlate_slider", "Tage ohne Ausfall mit spätem Auftrag",
                                             "Höchstens so viele wie Tage ohne Ausfall.")
        st.markdown("**Versuch (je 100 Tage)**")
        values["exp0_slider"] = own_slider("exp0_slider", "Versuch ohne Ausfall: späte Tage",
                                           "Ausfall an zufälligen Tagen derselben Grundgesamtheit verhindert.")
        values["exp1_slider"] = own_slider("exp1_slider", "Versuch mit Ausfall: späte Tage",
                                           "Ausfall an zufälligen Tagen derselben Grundgesamtheit erzwungen.")

values["mono_checkbox"] = bool(P.current("mono_checkbox"))
P.sync_query_params(values)

settings = S.Settings(
    source=source, mono=values["mono_checkbox"],
    **{field: values[state_key] for field, state_key in P.PRESET_KEYS.items() if state_key in values and field not in ("source", "mono")},
)
an = E.analyse(settings)
blocked = E.verdict_blocked(an)

# --- Kernfrage ---------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Lag es am Ausfall?")
if an.data is not None:
    left, right = st.columns([3, 2])
    left.markdown(observation_table(an.data, an.is_model))
    right.markdown(trial_table(an.data, an.is_model))
    if an.is_model:
        st.caption("Maschinentag: Anteile aller Tage, aus dem Modell exakt gerechnet (angezeigt auf zwei Stellen).")
    else:
        st.caption("Eigene Zahlen: Tage je 100. Der Versuch beschreibt dieselbe Grundgesamtheit wie die Beobachtung.")
if blocked:
    show(blocked)
else:
    digits = F.digits_for(an.bounds)
    m1, m2, m3 = st.columns(3)
    lo_text, hi_text = F.bound_texts(an.bounds, digits)
    m1.metric("PN mindestens", lo_text)
    m2.metric("PN höchstens", hi_text)
    m3.metric("Mehr als die Hälfte?", {B.JA: "ja", B.NEIN: "nein", B.OFFEN: "offen"}[B.judgement(an.bounds)]
              + (" (knapp)" if B.near_half(an.bounds) else ""))
    chart(V.build_interval_bars([{"label": "PN aus Beobachtung und Versuch", "bounds": an.bounds, "note": None, "style": "main"}]), "main_chart")
    show(E.verdict_main(an))
    note = E.knapp_note(an.bounds)
    if note:
        st.markdown(note)
    fractions = F.interval_fraction(an.bounds)
    st.caption("Gestrichelte Linie: 1/2. Angezeigte untere Schranken sind abgerundet, obere aufgerundet; ein PN-Punkt, der sich mit den "
               "gezeigten Stellen nur gerundet schreiben lässt, steht mit ≈."
               + (f" Als Bruch: {fractions}." if fractions and not an.is_model else ""))
day_choice = st.session_state.get("daytype_select", E.DAY_CHOICES[0])
st.download_button("📄 PDF herunterladen", data=lambda: PDF.build_pdf(an, day_choice), file_name="notwendig-oder-hinreichend.pdf",
                   mime="application/pdf", on_click="ignore", key="pdf_download")

st.markdown("---")

# --- Experiment 1 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Was weiß man? Informationsstände")
if blocked:
    show(blocked)
else:
    P.seed_widget("mono_checkbox")
    st.checkbox("Annahme: Der Ausfall macht keinen Tag pünktlich (Monotonie)", key="mono_checkbox")
    P.keep("mono_checkbox")
    st.caption(TX.ASSUMPTION_SCOPE_NOTE)
    chart(V.build_interval_bars(E.state_rows(an)), "states_chart")
    st.caption(TX.ONLY_TRIAL_NOTE)
    st.caption("„Anderer Fall“ ist ein verspäteter Tag aus dem Versuch, dessen Ausfall zugeteilt wurde: eine andere Gruppe und eine andere "
               "Frage.")
    show(E.verdict_naive(an))
    show(E.verdict_monotony(an))
    ps = B.ps_bounds(an.data)
    st.markdown("\n".join([
        "| Ohne Annahme, Beobachtung und Versuch | Intervall |", "|---|---|",
        f"| PS | {F.interval(ps, 3) if ps else 'nicht definiert (keine pünktlichen Tage ohne Ausfall)'} |",
        f"| PNS | {F.interval(B.pns_bounds(an.data), 3)} |",
    ]))
    st.caption(TX.PS_EXPLANATION)

st.markdown("---")

# --- Experiment 2 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Zwei Welten, dieselben Daten")
if blocked:
    show(blocked)
else:
    st.markdown("Jeder Ausfalltag gehört zu einem von vier Typen: spät mit und ohne Ausfall, nur mit, nur ohne oder nie. Bei festen "
                "Datenzahlen lässt sich unter den Ausfalltagen höchstens eine Zahl verstellen: wie viele mit **und** ohne Ausfall spät sind.")
    if not E.has_room(an):
        choice = 0 if an.is_model else E.overlap_day_range(an)[0]
        st.caption("Kein Regler: Es gibt nur eine verträgliche Aufteilung der Ausfalltage.")
    elif an.is_model:
        choice = st.slider("Ausfalltage, die mit und ohne Ausfall spät sind: Lage zwischen kleinstem und größtem Wert (%)", 0, 100, 50,
                           key="overlap_model_slider",
                           help="0 = kleinste, 100 = größte Überschneidung, die zu den Daten passt.")
    else:
        low, high = E.overlap_day_range(an)
        choice = st.slider("So viele Ausfalltage (von je 100 Tagen) sind mit und ohne Ausfall spät", low, high, (low + high) // 2,
                           key=f"overlap_own_{low}_{high}",
                           help="Von der kleinsten bis zur größten Zahl, die zu den Daten passt.")
    table = T.type_table(an.data, E.overlap_value(an, choice))
    shares = T.exposed_shares(table)
    card_types = (C.CARD_BOTH, C.CARD_NEEDED, C.CARD_HELPED, C.CARD_NEVER)
    left, right = st.columns([2, 3])
    with left:
        if an.is_model:
            counts = T.card_counts(shares, 100)
            st.markdown("**Ausfalltage:** 100 Karten, je Karte 1 % der Ausfalltage (gerundet)")
        else:
            total = int(an.data.exposed * C.DAYS)
            counts = tuple(int(share * total) for share in shares)
            st.markdown(f"**Die {total} Ausfalltage** als Karten")
        chart(V.build_cards(list(zip(card_types, counts))), "world_cards")
        st.markdown("\n".join(f"- {sign} {name}: {F.percent(share)} % der Ausfalltage" for (_, sign, name), share in zip(card_types, shares)))
    with right:
        generated = T.six_numbers(table)
        labels = {"a": "Ausfall spät (a)", "b": "Ausfall pünktlich (b)", "c": "kein Ausfall spät (c)", "d": "kein Ausfall pünktlich (d)",
                  "p0": "Versuch ohne Ausfall spät (p0)", "p1": "Versuch mit Ausfall spät (p1)"}
        lines = ["| Datenzahl | in den Daten | aus dieser Aufteilung | |", "|---|---:|---:|---|"]
        for name, label in labels.items():
            given = getattr(an.data, name)
            state = "unverändert" if generated[name] == given else "geändert"
            lines.append(f"| {label} | {amount(given, an.is_model)} | {amount(generated[name], an.is_model)} | {state} |")
        st.markdown("\n".join(lines))
    chart(V.build_interval_bars([{"label": "PN-Intervall, Kreis: diese Aufteilung", "bounds": an.bounds, "note": None, "style": "main",
                                  "marker": T.pn_of(table)}]), "world_bar")
    show(E.verdict_overlap(an, table))
    show(E.line_exposed(an, table))
    show(E.line_unexposed(an))
    st.caption(TX.SEVERAL_WORLDS)
    if an.is_model:
        st.caption(TX.MODEL_WORLDS_NOTE)

st.markdown("---")

# --- Experiment 3 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Welches Risikoverhältnis?")
if blocked:
    show(blocked)
else:
    st.markdown("**Beobachtung:** Anteil später Aufträge an Ausfalltagen geteilt durch den an Tagen ohne Ausfall. **Versuch:** p1/p0. "
                "**Ausfalltage:** r1/r0, wobei r0 der Anteil der Ausfalltage ist, die auch ohne Ausfall spät wären; r0 folgt erst aus "
                "Beobachtung **und** Versuch.")
    st.caption("Keine eigenen Regler: Die Seitenleiste bestimmt alle drei Verhältnisse. Ein schraffierter Balken heißt unbegrenzt.")
    chart(V.build_ratios(B.risk_ratios(an.data)), "ratio_chart")
    show(E.verdict_ratio(an))
    for addition in E.ratio_additions(an):
        show(addition)
    left, right = st.columns(2)
    with left:
        st.markdown("**PN-Schranken über p0** (Beobachtung fest, nur verträgliche Werte)")
        chart(V.build_curve(E.curve_points(an, "p0"), an.data.p0, an.bounds, "p0 (Versuch ohne Ausfall)"), "curve_p0")
    with right:
        st.markdown("**PN-Schranken über p1** (Beobachtung fest, nur verträgliche Werte)")
        chart(V.build_curve(E.curve_points(an, "p1"), an.data.p1, an.bounds, "p1 (Versuch mit Ausfall)"), "curve_p1")
    st.caption(TX.P1_SENTENCE)

st.markdown("---")

# --- Experiment 4 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Hilft der Tagestyp?")
if not an.is_model:
    show(E.verdict_daytype(an, E.DAY_CHOICES[0]))
else:
    day_choice = st.selectbox("Vom Fall ist der Tagestyp:", E.DAY_CHOICES, key="daytype_select")
    chart(V.build_interval_bars(E.daytype_rows(an, day_choice)), "daytype_chart")
    lines = ["| Tagestyp (Auftrag 6) | p0 | p1 | Versuchs-RR | PN, wenn der Typ des Falls bekannt ist |", "|---|---:|---:|---:|---|"]
    for day in an.data.day_types:
        lines.append(f"| {day.name} | {F.dec(day.p0, 4)} | {F.dec(day.p1, 4)} | {F.ratio(day.p1 / day.p0)} | "
                     f"{F.interval(B.day_type_bounds(day), 4)} |")
    st.markdown("\n".join(lines))
    st.caption("Mit Tagestyp heißt: Beobachtung und Versuch liegen für beide Tagestypen getrennt vor.")
    show(E.verdict_daytype(an, day_choice))
    st.markdown(TX.LOWER_NEVER_MOVES)
    st.caption(TX.OTHER_DATA_CAN_DECIDE)

st.markdown("---")

# --- Grenzen ---------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(TX.SAMPLE_INTRO)
st.markdown(TX.sample_table_markdown(TX.load_frozen()))
st.markdown(TX.SAMPLE_LIMIT)
st.markdown(TX.LIMITS)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/lag-es-am-ausfall-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Anteile der Tage mit und ohne Ausfall, an denen der Auftrag spät oder pünktlich war, und zwei Anteile aus einem Versuch an derselben Grundgesamtheit, alle ohne Stichprobenfehler. Gesucht ist, welche Werte die Wahrscheinlichkeit der Notwendigkeit dann annehmen kann, für einen zufällig gezogenen verspäteten Ausfalltag. Beobachtet wird $Y = Y_X$ (Konsistenz); beide potentiellen Ausgänge desselben Tages sieht man nie zugleich.

| Symbol | Bedeutung |
|---|---|
| $X$, $Y$ | Ausfall ($1$) oder nicht, Auftrag spät ($1$) oder pünktlich |
| $Y_0$, $Y_1$ | ob der Auftrag desselben Tages ohne bzw. mit Ausfall spät wäre |
| $a$, $b$, $c$, $d$ | Beobachtung: Ausfall spät, Ausfall pünktlich, kein Ausfall spät, kein Ausfall pünktlich |
| $p_0$, $p_1$ | Anteil später Tage im Versuch ohne bzw. mit Ausfall |
| $r_1$, $r_0$ | unter den Ausfalltagen: Anteil spät und Anteil, der auch ohne Ausfall spät wäre |
| PN | Anteil der verspäteten Ausfalltage, die ohne Ausfall pünktlich gewesen wären |
| $A_i$, $C_i$, $S_i$ | Maschinentag: Ankunft, Fertigstellung und Bearbeitungsdauer von Auftrag $i$ |
| $D$, $L$ | Länge des Stillstands und Frist für Auftrag 6 |
| $q$ | Anteil später Tage in der Beobachtung, $q = a + c$ |
| $r_{\text{beob}}$ | Anteil später Tage unter den Tagen ohne Ausfall, $c/(c+d)$ |
| PS, PNS | Wahrscheinlichkeit des Hinreichens; von Notwendigkeit und Hinreichen zugleich |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/lag-es-am-ausfall-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    for intro, formula in TX.MATH_BLOCKS:
        if intro:
            st.markdown(intro)
        st.markdown(f"$$\n{formula}\n$$")
    st.markdown(TX.MATH_CONSEQUENCES)
    st.markdown(f"$$\n{TX.MATH_MONOTONE}\n$$")
    st.markdown(TX.MATH_DAYTYPE_TEXT)
    st.markdown(f"$$\n{TX.MATH_DAYTYPE}\n$$")
    st.markdown(TX.MATH_MACHINE_TEXT)
    st.markdown(f"$$\n{TX.MATH_MACHINE}\n$$")
    st.markdown(TX.MATH_MACHINE_SUMS_TEXT)
    st.markdown(f"$$\n{TX.MATH_MACHINE_SUMS}\n$$")
    st.markdown(f"$$\n{TX.MATH_MACHINE_TRIAL}\n$$")
    st.markdown(TX.MATH_LITERATURE)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Ursachenzuschreibung: Ausfall bis Extremjahr](https://sebastianhanisch.net/konzepte-ursachenzuschreibung.html)."
)
