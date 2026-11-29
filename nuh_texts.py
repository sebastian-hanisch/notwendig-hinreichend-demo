"""Längere Anzeigetexte und die eingefrorene Stichprobentabelle. Alle Modelle und Zahlen sind ausgedacht."""

import json
from pathlib import Path

import nuh_constants as C

FROZEN_PATH = Path(__file__).resolve().parent / "nuh_frozen_samples.json"

URL_IDENT = "https://sebastianhanisch-identifizierbarkeit-demo.streamlit.app/"
URL_SENS = "https://sebastianhanisch-sensitivitaet-demo.streamlit.app/"

INTRO = (
    "An einem Tag mit Maschinenausfall wird ein Auftrag zu spät fertig. Wäre er **ohne den Ausfall** pünktlich gewesen? Die Seite fragt nach "
    "der **Wahrscheinlichkeit der Notwendigkeit (PN)**, dem Anteil der verspäteten Ausfalltage, die ohne Ausfall pünktlich gewesen wären; "
    "dazu kommen vier Experimente, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**. Direkt darunter erklärt "
    "**💬 In einfachen Worten** die Idee ohne Formeln."
)
GUIDING_LINE = f"**{C.LEITFRAGE}** Auf dieser Seite geht es um die **Daten**."
FICTION_NOTE = ("Alle Modelle und Zahlen sind ausgedacht. Keine Zahl ist eine Haftungs-, Rechts- oder Medizinaussage. Die Seite zieht keinen "
                "Zufall und hat deshalb keinen Zufalls-Seed.")

HOW_INTRO = (
    "Die **20 Ausfalltage** aus dem Beispiel **Hundert Tage**. Das sind eigene, runde Zahlen und **nicht** der gerundete Maschinentag: Dort "
    "sind die drei Risikoverhältnisse in der Voreinstellung 3,67, 2,60 und 2,03, hier 3, 2 und 1,5."
)
HOW_STEPS = """
1. **Beobachtung.** Von 100 Tagen hatten 20 einen Ausfall; an 15 davon war der Auftrag spät. Von den 80 Tagen ohne Ausfall waren 20 spät.
2. **Versuch.** An zufällig ausgewählten Tagen derselben Grundgesamtheit wird der Ausfall verhindert: Ohne Ausfall sind dann 30 von 100 Tagen spät. 20 davon sind die späten Tage, die ohnehin keinen Ausfall hatten. Also wären **10 der 20 Ausfalltage** auch ohne Ausfall spät.
3. **Zwei Marken auf 20 Karten.** 15 Karten sind „spät mit Ausfall“, 10 Karten „spät ohne Ausfall“. Beide Marken liegen auf mindestens 15 + 10 − 20 = **5** und höchstens **10** Karten.
4. **Notwendig** war der Ausfall auf den Karten, die nur mit Ausfall spät sind: 15 minus Überschneidung, also 5 bis 10 von 15. **PN liegt zwischen 1/3 und 2/3.** Welche Überschneidung gilt, steht nicht in diesen Daten.
"""

ONLY_TRIAL_NOTE = (
    "„Nur Versuch“ heißt: Über die Beobachtungstage ist nichts bekannt, auch nicht der Anteil der Ausfalltage, und es gilt keine "
    "Zusatzannahme. Kennt man den Anteil der Ausfalltage, kann das Intervall enger sein: Bei 90 % Ausfalltagen und im Versuch 90 % späten "
    "Tagen ohne wie mit Ausfall ist PN höchstens 1/8."
)
ASSUMPTION_SCOPE_NOTE = ("Das Kästchen wirkt nur in Experiment 1: auf den Balken „Beobachtung und Versuch“ und auf eine zusätzliche Zeile "
                         "darunter, beides auch im PDF. Alle anderen Balken, die Kernfrage und die Experimente 2 bis 4 rechnen ohne die "
                         "Annahme.")
PS_EXPLANATION = (
    "**PS** (Wahrscheinlichkeit des Hinreichens): unter den pünktlichen Tagen ohne Ausfall der Anteil, der mit Ausfall spät gewesen wäre. "
    "**PNS**: der Anteil aller Tage, die ohne Ausfall pünktlich und mit Ausfall spät wären."
)
SEVERAL_WORLDS = ("Wo mehrere Welten passen, sagen diese Daten nicht, welche vorliegt. Damit beschäftigt sich das zweite Stück der Reihe.")
MODEL_WORLDS_NOTE = (
    "Im Maschinentag rechnet Experiment 2 mit den sechs zusammengefassten Zahlen ohne Tagestyp. Liegen die Daten je Tagestyp vor "
    "(Experiment 4), können obere Aufteilungen wegfallen."
)
P1_SENTENCE ="Ohne Monotonieannahme ändert p1 die PN-Schranke bei fester Beobachtung nicht, solange p1 zu ihr passt."
LOWER_NEVER_MOVES = (
    "In diesem Modell bewegt der Tagestyp beim unbekannten Fall die untere Schranke nie, weil der Ausfall an keinem Tagestyp das "
    "Verspätungsrisiko senkt."
)
OTHER_DATA_CAN_DECIDE = (
    "Mit anderen Daten kann er entscheiden. Ein ausgedachtes Beispiel teilt die hundert Tage in 40 volle und 60 ruhige Tage auf: Mit den "
    "dafür gewählten Zahlen je Tagestyp (in der README) wird aus [1/3; 2/3] das Intervall [1/3; 7/15], und aus „offen“ wird „höchstens die "
    "Hälfte“. Die Aufteilung in 40 und 60 Tage allein legt das nicht fest."
)


def load_frozen() -> dict:
    return json.loads(FROZEN_PATH.read_text(encoding="utf-8"))


def share_text(share: float) -> str:
    """Anteil in Prozent: eine Stelle ab 1 %, vier darunter; Werte unter 0,00005 % heißen 'unter 0,0001 %'."""
    value = 100.0 * share
    if value < 0.00005:
        return "unter 0,0001 %"
    digits = 1 if value >= 1 else 4
    return f"{value:.{digits}f} %".replace(".", ",")


APP_SAMPLE_LABELS = {
    "rand20": "Hundert Tage, p0 = 20 %",
    "mitte30": "Hundert Tage, p0 = 30 %",
    "maschinentag": "Maschinentag (Voreinstellung)",
}


def sample_table_markdown(frozen: dict) -> str:
    sizes = frozen["sizes"]
    head = "| Anteile aus | " + " | ".join(f"n = {_thousands(n)}" for n in sizes) + " |"
    lines = [head, "|---|" + "---:|" * len(sizes)]
    for case in frozen["cases"]:
        if case["shown_in_app"]:
            cells = " | ".join(share_text(case["exact"][str(n)]) for n in sizes)
            lines.append(f"| {APP_SAMPLE_LABELS[case['key']]} | {cells} |")
    return "\n".join(lines)


def _thousands(n: int) -> str:
    return f"{n:,}".replace(",", " ")


SAMPLE_INTRO = (
    "**Die Zahlen dieser Seite sind Anteile, keine Stichprobe.** Die Tabelle zeigt, wie oft die Anteile einer Stichprobe, als exakte "
    "Anteile genommen, unverträglich sind (keine Typentabelle erzeugt genau diese sechs Zahlen), obwohl die wahren Anteile verträglich "
    "sind. Gezogen werden eine Beobachtung mit n Tagen und im Versuch je n Tage "
    "ohne und mit Ausfall, alle drei unabhängig. Die Werte sind exakt gerechnet (bis auf Gleitkomma) und vorab gespeichert."
)
SAMPLE_LIMIT = (
    "Liegt genau eine Grenze mit einem Wert zwischen 0 und 1 an (hier p0 = 20 %), nähert sich bei drei unabhängigen, gleich großen "
    "Stichproben der Anteil der unverträglichen mit mehr Daten der Hälfte; in anderen Grenzfällen kann er anders sein."
)
LIMITS = f"""
- **Dieselbe Grundgesamtheit.** Beobachtung und Versuch müssen dieselben Tage beschreiben. Im Modell lässt sich der Ausfall an zufälligen Tagen verhindern; in einem Betrieb geht das nur, soweit sich Ausfälle verhindern lassen.
- **Welcher Fall?** PN gilt hier für einen zufällig gezogenen verspäteten Ausfalltag. Wer mehr über den Tag weiß, fragt nach einer anderen Gruppe (Experiment 4).
- **Nicht gebaut:** Zwischengrößen (Mediatoren) und die Schätzunsicherheit der Schranken.
- **1 − p0/p1** ist erst unter Exogenität (der Ausfall hängt nicht an den potentiellen Ausgängen) **und** Monotonie gleich PN; unter Exogenität ohne Monotonie ist max(0, 1 − p0/p1) nur die untere Schranke.
- **Ohne Versuch** und für eine mittlere Wirkung fragt die [Demo zur Identifizierbarkeit]({URL_IDENT}) nach zwei Welten mit denselben Daten. Hier ist der Versuch bekannt, und offen bleiben kann die Frage am Einzelfall.
- **Eine andere Frage** ist, wie stark ein verborgener Confounder sein müsste, um ein beobachtetes Risikoverhältnis zu erklären (E-Wert in der [Sensitivitäts-Demo]({URL_SENS})). „Über 2“ ist auf dieser Seite eine Aussage über den Einzelfall bei bekannter Datenlage.
- Keine Aussage über Haftung, Recht oder Medizin.
"""

MATH_DEFINITIONS = (
    r"""\mathrm{PN} = P(Y_0{=}0 \mid X{=}1, Y{=}1), \qquad \mathrm{PS} = P(Y_1{=}1 \mid X{=}0, Y{=}0), \qquad \mathrm{PNS} = P(Y_0{=}0, Y_1{=}1)""",
)

MATH_BLOCKS = [
    ("**Definitionen** (PS ist nur für $d > 0$ definiert, PN nur für $a > 0$):", MATH_DEFINITIONS[0]),
    ("**Verträglichkeit.** Eine gemeinsame Verteilung von $(X, Y_0, Y_1)$ erzeugt Beobachtung und Versuch genau dann, wenn",
     r"c \le p_0 \le 1 - d, \qquad a \le p_1 \le 1 - b"),
    ("**PN bei Beobachtung plus Versuch** (Tian und Pearl 2000). $p_1$ kommt nicht vor:",
     r"\max\Big(0, \tfrac{q - p_0}{a}\Big) \le \mathrm{PN} \le \min\Big(1, \tfrac{1 - p_0 - d}{a}\Big)"),
    ("**PS** und **PNS** bei denselben Daten:", r"\max\Big(0, \tfrac{p_1 - q}{d}\Big) \le \mathrm{PS} \le \min\Big(1, \tfrac{p_1 - a}{d}\Big)"),
    ("", r"\max(0,\, p_1 - p_0,\, q - p_0,\, p_1 - q) \le \mathrm{PNS} \le \min(p_1,\, 1 - p_0,\, a + d,\, p_1 - p_0 + b + c)"),
    ("**Umgeschrieben auf die Ausfalltage** (elementare Umformung):",
     r"r_1 = \frac{a}{a + b}, \qquad r_0 = \frac{p_0 - c}{a + b}, \qquad "
     r"\max\Big(0, 1 - \tfrac{r_0}{r_1}\Big) \le \mathrm{PN} \le \min\Big(1, \tfrac{1 - r_0}{r_1}\Big)"),
]
MATH_CONSEQUENCES = r"""
Daraus folgt: Die untere Schranke liegt genau dann über 1/2, wenn $r_1/r_0 > 2$ oder $r_0 = 0$. Das Intervall ist genau dann $[0, 1]$, wenn $r_1 \le r_0 \le 1 - r_1$, und genau dann ein Punkt, wenn $r_0 \in \{0, 1\}$ oder $r_1 = 1$. „Knapp“ heißt auf der Seite: Eine Schranke liegt höchstens 0,01 von 1/2 entfernt. Das Urteil „mehr als die Hälfte“, „höchstens die Hälfte“ oder „offen“ ist eine Rechenschwelle, keine Rechtsaussage.

**Exogenität** heißt hier: $(Y_0, Y_1)$ ist unabhängig von $X$ (bei Tian und Pearl: starke Exogenität). Dann ist $r_1 = p_1$ und $r_0 = p_0$, und aus „Versuchs-Risikoverhältnis über 2“ folgt PN über 1/2; notwendig ist das nicht. Die Fehlrechnung der Seite setzt $r_{\text{beob}}$ an die Stelle von $r_0$.

**Monotonie** heißt: An keinem Tag ist $Y_0 = 1$ und $Y_1 = 0$. Bei verträglichen Daten passt sie genau dann zu den Zahlen, wenn $p_0 \le q \le p_1$; dann ist
"""
MATH_MONOTONE = r"\mathrm{PN} = \frac{q - p_0}{a}"
MATH_DAYTYPE_TEXT = (
    "**Mit Tagestyp** $Z$, wenn Beobachtung und Versuch je Tagestyp vorliegen, der Typ des Falls aber unbekannt ist: je Typ rechnen "
    r"($r_{1z}, r_{0z}$ für die Ausfalltage des Typs) und mit $w_z = P(Z{=}z \mid X{=}1, Y{=}1)$ gewichten."
)
MATH_DAYTYPE = (r"\sum_z w_z \max\Big(0, 1 - \tfrac{r_{0z}}{r_{1z}}\Big) \le \mathrm{PN} \le "
                r"\sum_z w_z \min\Big(1, \tfrac{1 - r_{0z}}{r_{1z}}\Big)")
MATH_MACHINE_TEXT = (
    "**Der Maschinentag.** Eine Maschine, sechs Aufträge in fester Reihenfolge, leerer Start. Bearbeitungsdauer $S_i$ gleich 1, 2 oder 3 mit "
    "Wahrscheinlichkeit 0,3, 0,5 oder 0,2, unabhängig. Tagestyp $Z$: ruhig (Ankunft 0, 2, 4, 6, 8, 10) oder voll (0, 1, 3, 4, 6, 8) mit "
    "Anteil $v_z$. $A_i$ ist die Ankunft, $C_i$ die Fertigstellung von Auftrag $i$. Je Tagestyp tritt der Ausfall mit Rate $u_z$ ein, unabhängig von den Dauern; er legt die Maschine vor Auftrag 3 für $D$ "
    "Zeiteinheiten still. Spät ($Y = 1$) heißt: Die Durchlaufzeit von Auftrag 6 ist größer als die Frist $L$."
)
MATH_MACHINE = (r"C_i = \max(C_{i-1}, A_i) + D \cdot X \cdot \mathbb{1}[i = 3] + S_i, \qquad C_0 = 0, \qquad "
                r"Y = \mathbb{1}[C_6 - A_6 > L]")
MATH_MACHINE_SUMS_TEXT = (
    "$p_{0z}$ und $p_{1z}$ sind $P(Y{=}1)$ am Tagestyp $z$ ohne bzw. mit Stillstand, exakt durch Vorwärtsrechnung über die Verteilung von "
    "$C_i$. Daraus:"
)
MATH_MACHINE_SUMS = (r"a = \sum_z v_z u_z p_{1z}, \quad b = \sum_z v_z u_z (1 - p_{1z}), \quad c = \sum_z v_z (1 - u_z) p_{0z}, \quad "
                     r"d = \sum_z v_z (1 - u_z)(1 - p_{0z})")
MATH_MACHINE_TRIAL = r"p_0 = \sum_z v_z p_{0z}, \qquad p_1 = \sum_z v_z p_{1z}, \qquad r_{1z} = p_{1z}, \quad r_{0z} = p_{0z}"
MATH_LITERATURE = (
    "Das Modell legt nur die Randverteilungen je Welt fest; wie derselbe Tag in beiden Welten zusammenhängt, ist damit nicht festgelegt. Die "
    "Seite zeigt deshalb keine „wahre PN“ des Maschinentags.\n\n"
    "**Literatur.** Die Seite beansprucht nichts Neues. Definitionen und Schranken: Tian und Pearl "
    "(2000), https://ftp.cs.ucla.edu/pub/stat_ser/R271-A.pdf. Schichtung nach einer beim Fall unbekannten Kovariate: Dawid und Musio, "
    "https://arxiv.org/pdf/2104.00119. „Risikoverhältnis über 2“: Dawid, Musio und Fienberg, https://arxiv.org/pdf/1311.7513."
)
