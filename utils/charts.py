# ============================================================
# PLOTLY CHART BUILDERS
#
# Pure functions: given already-computed scores, return a
# plotly.graph_objects.Figure. No I/O, no Chainlit imports here,
# so these are easy to unit test independently of the chat app.
# ============================================================

import plotly.graph_objects as go


def build_radar_chart(category_scores: dict, job_role: str = "") -> go.Figure:
    """Skill-gap radar: current coverage per category vs the 100% benchmark."""
    categories = list(category_scores.keys())
    values = list(category_scores.values())

    # Close the polygon by repeating the first point
    categories_closed = categories + [categories[0]]
    values_closed = values + [values[0]]
    benchmark_closed = [100] * (len(categories) + 1)

    fig = go.Figure()

    fig.add_trace(go.Scatterpolar(
        r=benchmark_closed,
        theta=categories_closed,
        name="Target Benchmark",
        line=dict(color="rgba(150,150,150,0.5)", dash="dot"),
        fill="none",
    ))

    fig.add_trace(go.Scatterpolar(
        r=values_closed,
        theta=categories_closed,
        name="Your Coverage",
        line=dict(color="#6C5CE7"),
        fillcolor="rgba(108,92,231,0.35)",
        fill="toself",
    ))

    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        title=f"Skill Coverage vs {job_role or 'Target Role'} Benchmark",
        showlegend=True,
        margin=dict(t=60, b=30, l=40, r=40),
    )

    return fig


def build_readiness_gauge(score: int, title: str = "Placement Readiness") -> go.Figure:
    """0-100 readiness gauge, color-banded to match decision_agent's
    own interpretation scale (see decision_agent.py prompt)."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        title={"text": title},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "#6C5CE7"},
            "steps": [
                {"range": [0, 40], "color": "#FDE2E2"},
                {"range": [40, 60], "color": "#FDF3D0"},
                {"range": [60, 75], "color": "#E7F3D0"},
                {"range": [75, 90], "color": "#D4EFDF"},
                {"range": [90, 100], "color": "#B7E4C7"},
            ],
        },
    ))
    fig.update_layout(margin=dict(t=50, b=10, l=30, r=30), height=300)
    return fig
