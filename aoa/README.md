# EvoGen
Intelligent Evolutionary Optimization and Algorithm Benchmarking Simulator

## Windows 10/11 (Intel or AMD 64-bit)

Extract the entire ZIP into a new folder. In Anaconda Prompt, change to the folder containing app.py and engine.exe. Run

```bat
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Python 3.11 or 3.12 is recommended. If you prefer a separate Anaconda environment, first run these commands

```bat
conda create -n evogen python=3.12 pip -y
conda activate evogen
```

The included engine.exe was built from engine.cpp using MinGW-w64 for Windows x64. No compiler is required to run this build or to execute python test.py. A Windows compiler is needed only to rebuild after editing engine.cpp. For example, install MSYS2 and run the following in its UCRT64 shell

```sh
pacman -S --needed mingw-w64-ucrt-x86_64-gcc
```

If MSYS2 is in its default location, run the following in Anaconda Prompt from the project folder to rebuild

```bat
set "PATH=C:\msys64\ucrt64\bin;%PATH%"
g++ --version
python build_engine.py
python test.py
```

Restart Streamlit after rebuilding. On Windows the program uses the existing executable regardless of file modification times.

## Run on Linux or WSL
Use Python 3.11 or 3.12 and g++ with C++17 support. Extract the archive, open the EvoGen directory in a terminal and run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python test.py
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. The bridge compiles engine.cpp when needed. No server credentials or external data are required.

## Classroom walkthrough

1. Pick 0/1 Knapsack, capacity 10 and Greedy. Step through items ranked by value divided by weight. Items 1, 5 and 6 use 9 units and earn 25. The remaining unit cannot accommodate another item.
2. Switch to Brute force. Bit positions run left to right from item 1 through 6. Each step tests a subset. Jump to result to see 110100. Items 1, 2 and 4 weigh exactly 10 and earn 28.
3. Switch to Dynamic programming. Cell (i,c) holds the best value using the first i items within capacity c. Skipping reads directly above. Taking adds the item's value to the previous row at the remaining capacity. Reading the previous row prevents reuse. At (4,10), taking item 4 adds 14 to the 14 already achievable at (3,5).
4. Switch to Travelling Salesman. Compare all 5! tours with nearest neighbor. Tours start and finish at 0. Reversals have equal Euclidean length. In Held–Karp DP a row encodes a set of visited cities, with city 1 on the left. A column fixes the endpoint. Remove that endpoint and try each predecessor. Only after visiting all cities do we add the return edge.
5. Select Genetic algorithm. Start, pause and advance one step at a time. Eight random chromosomes form generation zero. Larger fitness wins a two-way tournament. Fitness is reciprocal distance for tours or feasible value for packing. Overweight candidates score zero. The empty bag is a feasible fallback if all candidates score zero. Parents can repeat. Crossover keeps a prefix and fills unused cities in the other parent's order, or copies its bit suffix. Mutation swaps cities or flips one bit. One elite survives unchanged and seven children fill the next generation. Fitness steps show the incoming population. Selection uses the old population. The trend samples completed generations and the initial population.
6. Try mutation at 0% and 100% with the same seed. Record when the best score changes. Compare several seeds before drawing conclusions. A heuristic may match the optimum on one instance and miss it on another.

## Implementation guide

Read engine.cpp in order from representation and fitness through brute force, greedy, DP and evolution. The show function emits tab-separated events containing stage, candidate, explanation, incumbent, generation, population and DP cell coordinates and value. Inspect a trace directly with

```sh
./engine tsp ga 10 10 25 42 trace
./engine pack dp 10 10 25 42 bench
```

Arguments are problem (tsp or pack), method (ga, brute, greedy or dp), capacity, generations, mutation percent, seed and mode. bridge.py caches complete traces. app.py replays them. Pause controls playback after computation. test.py independently enumerates optima and checks the interface. If changing the six fixed cities or items, update the constants in the engine, charts and tests together.

## Interpreting measurements

Benchmark runs disable event output. They still include solution bookkeeping and some explanation construction. Mean wall time covers 100 repetitions with the same settings in one C++ process. Peak memory comes from Windows PeakWorkingSetSize or Linux VmHWM and includes executable and library pages. It cannot isolate algorithm allocations at this scale. Gap is 100 times absolute difference from the brute-force optimum divided by that optimum. Zero is ideal. The examples are deliberately small enough to replay exhaustively. They cannot establish large-input performance.
