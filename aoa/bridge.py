from build_engine import binary, ensure_engine
import subprocess
import streamlit as st


@st.cache_data
def run(problem, method, capacity, generations, mutation, seed, mode, version):
    args = [problem, method, capacity, generations, mutation, seed, mode]
    result = subprocess.check_output([binary, *map(str, args)], encoding="utf-8")
    if mode == "bench":
        solution, score, time, memory = result.split()
        return solution, float(score), float(time), int(memory)
    return [line.split("\t") for line in result.splitlines()]


def simulate(problem, method, settings, mode="trace"):
    ensure_engine()
    return run(problem, method, *settings, mode, binary.stat().st_mtime_ns)
