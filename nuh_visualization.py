"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import nuh_constants as C
import nuh_format as F

STYLE_COLORS = {"main": C.COLOR_MAIN, "wrong": C.COLOR_WRONG, "other": C.COLOR_OTHER, "neutral": C.COLOR_GREY}
ROW_HEIGHT = 62
GAP = 0.45


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height):
    fig.update_layout(height=height, margin=dict(l=12, r=12, t=8, b=8), plot_bgcolor="rgba(0,0,0,0)", separators=",.", showlegend=False)
    return lock_axes(fig)


def bar_label(row) -> str:
    """Beschriftung über einem Balken: Name und Intervall (nach außen gerundet) bzw. Punkt, oder der Grund, warum es keines gibt."""
    if row["bounds"] is None:
        return f"{row['label']}: {row['note']}"
    return f"{row['label']}: {F.interval(row['bounds'])}"


def build_interval_bars(rows):
    """PN-Intervalle untereinander auf [0, 1] mit der Marke 0,5. Ein Punktintervall erscheint als Raute."""
    fig = go.Figure()
    y = 0.0
    for row in rows:
        if row.get("gap"):
            y += GAP
        color = STYLE_COLORS[row.get("style", "main")]
        fig.add_annotation(x=0, y=y - 0.34, text=bar_label(row), showarrow=False, xanchor="left", yanchor="middle", font=dict(size=13))
        fig.add_trace(go.Scatter(x=[0, 1], y=[y, y], mode="lines", line=dict(color="rgba(128,128,128,0.25)", width=3), hoverinfo="skip"))
        if row["bounds"] is not None:
            lo, hi = float(row["bounds"][0]), float(row["bounds"][1])
            hover = f"{row['label']}: {F.interval(row['bounds'])}<extra></extra>"
            if row["bounds"][0] == row["bounds"][1]:
                fig.add_trace(go.Scatter(x=[lo], y=[y], mode="markers", marker=dict(symbol="diamond", size=15, color=color),
                                         hovertemplate=hover))
            else:
                dash = "dot" if row.get("style") == "wrong" else "solid"
                fig.add_trace(go.Scatter(x=[lo, hi], y=[y, y], mode="lines+markers", line=dict(color=color, width=11, dash=dash),
                                         marker=dict(symbol="line-ns-open", size=18, color=color, line=dict(width=3)), hovertemplate=hover))
        if row.get("marker") is not None:
            fig.add_trace(go.Scatter(x=[float(row["marker"])], y=[y], mode="markers",
                                     marker=dict(symbol="circle", size=15, color="#ffffff", line=dict(color="#222222", width=3)),
                                     hovertemplate=f"diese Aufteilung: {F.bound_texts((row['marker'], row['marker']))[0]}<extra></extra>"))
        y += 1.0
    fig.add_vline(x=0.5, line=dict(color=C.COLOR_HALF, width=2, dash="dash"))
    fig.update_xaxes(range=[-0.015, 1.015], tickvals=[0, 0.25, 0.5, 0.75, 1], ticktext=["0", "0,25", "0,5", "0,75", "1"], title_text="PN",
                     zeroline=False, showgrid=False)
    fig.update_yaxes(range=[y - 0.5, -0.65], visible=False)
    return _base(fig, int(ROW_HEIGHT * y) + 55)


def build_cards(counts, columns: int = 10):
    """Kartenraster: `counts` ist eine Folge von ((Farbe, Zeichen, Name), Anzahl). Jede Karte ist ein Quadrat mit Zeichen."""
    fig = go.Figure()
    position = 0
    total = sum(n for _, n in counts)
    for (color, sign, name), number in counts:
        if not number:
            continue
        cells = range(position, position + number)
        position += number
        fig.add_trace(go.Scatter(
            x=[i % columns for i in cells], y=[i // columns for i in cells], mode="markers+text", text=[sign] * number,
            textfont=dict(color="#ffffff", size=12), marker=dict(symbol="square", size=23, color=color), name=name,
            hovertemplate=f"{name}<extra></extra>",
        ))
    rows = max(1, -(-total // columns))
    fig.update_xaxes(range=[-0.7, columns - 0.3], visible=False)
    fig.update_yaxes(range=[rows - 0.4, -0.6], visible=False)
    return _base(fig, 29 * rows + 20)


def build_ratios(ratios: dict):
    """Drei Risikoverhältnisse nebeneinander mit der Marke 2. 'unbegrenzt' ist ein schraffierter Balken bis an den oberen Rand."""
    names = {"beobachtung": "Beobachtung", "versuch": "Versuch", "ausfalltage": "Ausfalltage (r1/r0)"}
    finite = [float(v) for v in ratios.values() if not isinstance(v, str)]
    top = max([3.0, *finite]) * 1.15
    heights, labels, patterns, colors = [], [], [], []
    for key in names:
        value = ratios[key]
        if value == "unbegrenzt":
            heights.append(top * 0.9)
            patterns.append("/")
        elif value == "nicht definiert":
            heights.append(0)
            patterns.append("")
        else:
            heights.append(float(value))
            patterns.append("")
        labels.append(F.ratio(value))
        colors.append(C.COLOR_MAIN if key == "ausfalltage" else C.COLOR_GREY)
    fig = go.Figure(go.Bar(x=list(names.values()), y=heights, text=labels, textposition="outside", cliponaxis=False,
                           marker=dict(color=colors, pattern=dict(shape=patterns)), hovertemplate="%{x}: %{text}<extra></extra>"))
    fig.add_hline(y=2, line=dict(color=C.COLOR_HALF, width=2, dash="dash"), annotation_text="Marke 2", annotation_position="top left")
    fig.update_yaxes(range=[0, top * 1.08], title_text="Risikoverhältnis")
    return _base(fig, 320)


def build_curve(points, marker_x, marker_bounds, x_title: str):
    """PN-Schranken über einem Versuchswert bei fester Beobachtung, mit der aktuellen Marke. Die Werte beim Überfahren kommen als
    fertige Texte aus `nuh_format` (Schranken nach außen gerundet, Punkte kaufmännisch)."""
    xs = [float(p[0]) for p in points]
    texts = [F.bound_texts((p[1], p[2])) for p in points]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[float(p[1]) for p in points], mode="lines", name="untere Schranke",
                             line=dict(color=C.COLOR_MAIN, width=3), customdata=[lower for lower, _ in texts],
                             hovertemplate="untere: %{customdata}<extra></extra>"))
    fig.add_trace(go.Scatter(x=xs, y=[float(p[2]) for p in points], mode="lines", name="obere Schranke",
                             line=dict(color=C.COLOR_OTHER, width=3, dash="dash"), fill="tonexty", fillcolor="rgba(47,107,101,0.14)",
                             customdata=[upper for _, upper in texts], hovertemplate="obere: %{customdata}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[float(marker_x)] * 2, y=[float(v) for v in marker_bounds], mode="markers",
                             marker=dict(size=11, color="#222222", symbol="circle"), name="jetzt",
                             customdata=list(F.bound_texts(marker_bounds)), hovertemplate="jetzt: %{customdata}<extra></extra>"))
    fig.add_hline(y=0.5, line=dict(color=C.COLOR_HALF, width=1.5, dash="dash"))
    fig.update_xaxes(title_text=x_title, tickformat=".2f")
    fig.update_yaxes(range=[-0.03, 1.03], title_text="PN-Schranken")
    fig = _base(fig, 300)
    fig.update_layout(separators=",.", showlegend=True, legend=dict(orientation="h", y=-0.28, x=0), margin=dict(b=10))
    return fig
