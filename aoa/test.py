from itertools import permutations, product
from math import dist, isclose
from subprocess import check_output
from build_engine import binary, ensure_engine
from streamlit.testing.v1 import AppTest

ensure_engine()
points = [(1, 4), (2, 8), (6, 9), (9, 5), (8, 1), (4, 3)]


def evaluate(s):
    if p == "tsp":
        assert sorted(s) == list("12345")
        path = [points[int(i)] for i in "0" + s + "0"]
        return sum(dist(a, b) for a, b in zip(path, path[1:]))
    assert len(s) == 6 and set(s) <= set("01")
    w, v = [
        sum(int(a) * b for a, b in zip(s, d))
        for d in ([2, 3, 4, 5, 6, 1], [6, 8, 11, 14, 17, 2])
    ]
    return v if w <= c else -1


for p in ["tsp", "pack"]:
    for c in ([10] if p == "tsp" else range(1, 21)):
        opt = (
            min(evaluate("".join(s)) for s in permutations("12345"))
            if p == "tsp"
            else max(evaluate(s) for s in product("01", repeat=6))
        )
        for m in ["ga", "greedy", "dp", "brute"]:
            args = [binary, p, m, str(c), "10", "25", "42"]
            rows = [
                r.split("\t")
                for r in check_output(args + ["trace"], encoding="utf-8").splitlines()
            ]
            s, v, t, mem = check_output(args + ["bench"], encoding="utf-8").split()
            assert (
                rows[-1][1] == s
                and evaluate(s) >= 0
                and isclose(evaluate(s), float(v), rel_tol=1e-5)
            )
            if m in ("brute", "dp"):
                assert isclose(evaluate(s), opt)
            if m == "ga":
                scores = [evaluate(r[3]) for r in rows]
                assert scores == sorted(scores, reverse=p == "tsp")
                for r in rows:
                    evaluate(r[1])
            if m == "brute":
                assert len(rows) == (121 if p == "tsp" else 65)
            if m == "greedy" and c == 10:
                assert s == ("54321" if p == "tsp" else "100011")
print("84 solver cases passed")
app = AppTest.from_file("app.py", default_timeout=15).run()
for p in app.selectbox[0].options:
    app.selectbox[0].select(p).run()
    for m in app.selectbox[1].options:
        app.selectbox[1].select(m).run()
        assert not app.exception
        for i in [0, 1, 4, 3, 2, 5, 4]:
            app.button[i].click().run()
            assert not app.exception
            if i == 3:
                assert app.session_state.pos == 1
            if i == 5:
                assert app.subheader[0].value == "Finished"
            if i == 4:
                assert app.session_state.pos == 0
    app.radio[0].set_value("Benchmarks").run()
    assert not app.exception and len(app.dataframe[0].value) == 4
    app.radio[0].set_value("Simulation").run()
print("8 playback modes and both benchmark views passed")
