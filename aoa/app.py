import math
import streamlit as st
import plotly.graph_objects as go
from bridge import simulate

st.set_page_config("EvoGen · Algorithm lab", layout="wide")
st.markdown(
    """<style>
.block-container{padding-top:2.5rem;max-width:1350px}
[data-testid=stSidebar]{background:#10283d}
[data-testid=stSidebar] h2,[data-testid=stSidebar] label p,
[data-testid=stSidebar] h3{color:#ecf8ff}
[data-testid=stSidebar] h2{font-size:2rem;letter-spacing:-1px}
[data-testid=stBaseButton-primary]{background:#08796f;border-color:#08796f}
h1{letter-spacing:-1.4px}
</style>""",
    unsafe_allow_html=True,
)
methods = {
    "Genetic algorithm": "ga",
    "Brute force": "brute",
    "Greedy": "greedy",
    "Dynamic programming": "dp",
}
with st.sidebar:
    st.header("◈  EvoGen")
    problem = st.selectbox("Problem", ["Travelling Salesman", "0/1 Knapsack"])
    tour = problem.startswith("T")
    code = "tsp" if tour else "pack"
    name = st.selectbox("Algorithm", methods.keys())
    method = methods[name]
    capacity = 10 if tour else st.slider("Capacity", 1, 20, 10)
    speed = st.select_slider("Steps per second", [0.5, 1, 2, 4, 8], value=2)
    st.subheader("Genetic settings")
    generations = st.slider("Generations", 1, 30, 10)
    mutation = st.slider("Mutation chance (%)", 0, 100, 25)
    seed = st.number_input("Random seed", 0, 99999, 42)
settings = (capacity, generations, mutation, seed)
events = simulate(code, method, settings)
state = st.session_state
config = (code, method, settings)
if state.get("config") != config:
    state.update(config=config, pos=0, playing=False)

points = [(1, 4), (2, 8), (6, 9), (9, 5), (8, 1), (4, 3)]
weights = [2, 3, 4, 5, 6, 1]
values = [6, 8, 11, 14, 17, 2]
teal, blue, pale = "#078477", "#3060be", "#d3dfeb"


def totals(s):
    return [sum(int(b) * v for b, v in zip(s, data)) for data in (weights, values)]


def route(s, closed=True):
    return [0] + list(map(int, s)) + ([0] if closed else [])


def distance(ids):
    return sum(math.dist(points[a], points[b]) for a, b in zip(ids, ids[1:]))


def score(s):
    return distance(route(s)) if tour else totals(s)[1]


def chart(fig, height=300):
    fig.update_layout(
        height=height, margin=dict(t=20, b=15, l=15, r=15), showlegend=False
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def candidate(s, stage):
    fig = go.Figure()
    if tour:
        closed = stage not in ("Visit", "Compare") and not stage.startswith("Set")
        ids = route(s, closed)
        length = distance(ids)
        coords = [points[i] for i in ids]
        fig.add_scatter(
            x=[p[0] for p in coords],
            y=[p[1] for p in coords],
            mode="lines",
            line=dict(color=teal, width=3),
        )
        fig.add_scatter(
            x=[p[0] for p in points],
            y=[p[1] for p in points],
            mode="markers+text",
            text=list("012345"),
            textfont=dict(color="white", size=15),
            marker=dict(
                size=34,
                color=[
                    blue if i == 0 else teal if i in ids else "#879bb1"
                    for i in range(6)
                ],
            ),
        )
        fig.update_xaxes(visible=False, range=[0, 10])
        fig.update_yaxes(visible=False, range=[0, 10], scaleanchor="x")
        st.write(" → ".join(map(str, ids)))
        chart(fig)
        st.caption(
            f"Length {length:.3f}"
            + (
                f"  ·  Fitness = 1 / length = {1/length:.5f}"
                if closed
                else "  ·  Open path"
            )
        )
    else:
        w, v = totals(s)
        st.write(
            f"Weight {w} / {capacity}   ·   Value {v}   ·   Fitness {v if w<=capacity else 0}"
        )
        fig.add_bar(
            x=list(range(1, 7)),
            y=values,
            marker_color=[teal if b == "1" else pale for b in s],
            text=[f"v {v}<br>w {w}" for w, v in zip(weights, values)],
            textposition="outside",
        )
        fig.update_yaxes(range=[0, 23], title="Value")
        fig.update_xaxes(title="Item", dtick=1)
        chart(fig)
        st.caption(
            "Teal = selected  ·  v = value  ·  w = weight  ·  Overweight fitness is zero."
        )


def table(history):
    rows = 32 if tour else 7
    cols = 5 if tour else capacity + 1
    data = [[None] * cols for _ in range(rows)]
    if not tour:
        data[0] = [0] * cols
    for event in history:
        i, j, v = event[-3:]
        if int(i) >= 0:
            data[int(i)][int(j)] = round(float(v), 2)
    labels = (
        [format(i, "05b")[::-1] for i in range(rows)] if tour else list(range(rows))
    )
    st.caption(
        "Rows mark visited cities 1–5. Columns give the last city."
        if tour
        else "Rows count available items. Columns give capacity."
    )
    fig = go.Figure(
        go.Heatmap(
            z=data,
            y=labels,
            x=list(range(1, 6)) if tour else list(range(cols)),
            colorscale=["#e2f6f4", teal],
            showscale=False,
            texttemplate="%{z}",
            textfont_size=10,
        )
    )
    fig.update_yaxes(autorange="reversed", dtick=1, type="category")
    fig.update_xaxes(dtick=1, side="top")
    chart(fig, 760 if tour else 300)


st.title(problem)
st.caption(
    "Minimize the round trip through six cities, starting at 0."
    if tour
    else "Maximize value without exceeding capacity. Each item can be taken once."
)
view = st.radio(
    "Workspace",
    ["Simulation", "Benchmarks"],
    horizontal=True,
    label_visibility="collapsed",
)
if view == "Benchmarks":
    state.playing = False
    results = {
        label: simulate(code, m, settings, "bench") for label, m in methods.items()
    }
    optimum = results["Brute force"][1]
    rows = []
    for label, (solution, v, t, mem) in results.items():
        gap = 100 * abs(v - optimum) / optimum
        rows.append(
            {
                "Method": label,
                "Solution": solution,
                "Distance" if tour else "Value": v,
                "Gap (%)": round(gap, 3),
                "Mean (µs)": round(t, 2),
                "Peak memory (KiB)": mem or None,
            }
        )
    st.dataframe(rows, hide_index=True, width="stretch")
    st.subheader("Mean execution time · µs")
    chart(
        go.Figure(
            go.Bar(
                x=list(results), y=[r[2] for r in results.values()], marker_color=teal
            )
        )
    )
    st.caption(
        "100 C++ runs per method with the same seed, excluding startup, trace output and rendering. Peak resident memory includes the runtime. A blank means unavailable. Small differences may be noise. Gap is relative to brute force. Results are cached per configuration."
    )
    if st.button("Measure again"):
        st.cache_data.clear()
        st.rerun()
    st.stop()

last = len(events) - 1


def move(pos, playing=False):
    state.pos = max(0, min(pos, last))
    state.playing = playing


buttons = st.columns(5)


def control(label):
    if label == "Start":
        move(0 if state.pos == last else state.pos, True)
    elif label == "Reset":
        move(0)
    else:
        move(state.pos + {"Pause": 0, "Previous": -1, "Next Step": 1}[label])


for col, label in zip(buttons, ["Start", "Pause", "Previous", "Next Step", "Reset"]):
    col.button(
        label,
        on_click=control,
        args=(label,),
        width="stretch",
        type="primary" if label == "Start" else "secondary",
    )
if st.button("Jump to result"):
    move(last)


@st.fragment(run_every=1 / speed if state.playing else None)
def replay():
    if state.playing:
        state.pos = min(last, state.pos + 1)
        if state.pos == last:
            state.playing = False
            st.rerun()
    history = events[: state.pos + 1]
    stage, s, note, best, g, pop, *_ = history[-1]
    st.progress(
        len(history) / len(events),
        text=f"{name}   ·   Step {len(history)} of {len(events)}"
        + (f"   ·   Generation {g}" if method == "ga" else ""),
    )
    st.subheader(stage)
    st.info(note)
    left, right = st.columns(2 if method != "dp" or tour else [2, 3])
    with left:
        st.markdown(
            f"**Current chromosome**  `{s}`"
            if method == "ga"
            else f"**Candidate**  `{s}`"
        )
        candidate(s, stage)
    with right:
        st.markdown(
            f"**Best so far**  `{best}`  ·  {score(best):.3f}"
            if best
            else "**Awaiting a complete tour**"
        )
        if method == "dp":
            table(history)
        elif method == "ga":
            if stage == "Finished":
                pop = history[-2][5]
            st.caption(
                "New population" if stage == "Fitness" else "Population · 8 slots"
            )
            entries = [p.split(":") for p in pop.split()]
            if entries:
                st.dataframe(
                    [
                        {"Slot": i + 1, "Chromosome": a, "Fitness": float(b)}
                        for i, (a, b) in enumerate(entries)
                    ],
                    hide_index=True,
                    width="stretch",
                )
        else:
            st.caption("Recent decisions")
            for e in history[-5:][::-1]:
                st.write(f"`{e[1]}`  {e[0]} · {e[2]}")
    if method in ("ga", "brute"):
        st.markdown("**Best distance ↓**" if tour else "**Best value ↑**")
        series = [
            e
            for e in history
            if e[3]
            and (method == "brute" or e[0] in ("Initialize", "Generation complete"))
        ]
        if method == "ga":
            series = list({e[4]: e for e in series}.values())
        fig = go.Figure(
            go.Scatter(
                x=(
                    [int(e[4]) for e in series]
                    if method == "ga"
                    else list(range(1, len(series) + 1))
                ),
                y=[score(e[3]) for e in series],
                mode="lines+markers",
                line_color=blue,
            )
        )
        fig.update_xaxes(title="Generation" if method == "ga" else "Step")
        chart(fig, 200)


replay()
