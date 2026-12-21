#include <algorithm>
#include <chrono>
#include <cmath>
#include <fstream>
#include <iostream>
#include <random>
#include <string>
#include <vector>
#ifdef _WIN32
#include <windows.h>
#include <psapi.h>
#endif
using namespace std;

bool tour, trace;
int capacity, generations, rate, seed;
int x[] = {1, 2, 6, 9, 8, 4}, y[] = {4, 8, 9, 5, 1, 3};
int weight[] = {2, 3, 4, 5, 6, 1}, value[] = {6, 8, 11, 14, 17, 2};
mt19937 rng;
string best;
double record;
using Population = vector<string>;

double edge(int a, int b) { return hypot(x[a] - x[b], y[a] - y[b]); }
int total(string bits, int data[]) {
    int sum = 0;
    for (int i = 0; i < 6; i++)
        if (bits[i] == '1')
            sum += data[i];
    return sum;
}
// Maximize fitness for both problems. A shorter tour gets a larger reciprocal.
double fitness(string s) {
    if (!tour)
        return total(s, weight) > capacity ? 0 : total(s, value);
    double length = 0;
    int last = 0;
    for (char city : s) {
        length += edge(last, city - '0');
        last = city - '0';
    }
    return 1 / (length + edge(last, 0));
}
void consider(string s) {
    double f = fitness(s);
    if (f > record) {
        best = s;
        record = f;
    }
}
// One tab-separated row per visible decision.
void show(string stage, string s, string note, int gen = 0, Population pop = {},
          int row = -1, int col = -1, double cell = 0) {
    if (!trace)
        return;
    cout << stage << '\t' << s << '\t' << note << '\t' << best << '\t' << gen << '\t';
    for (string p : pop)
        cout << p << ':' << fitness(p) << ' ';
    cout << '\t' << row << '\t' << col << '\t' << cell << '\n';
}
string bits(int mask, int n) {
    string s(n, '0');
    for (int i = 0; i < n; i++)
        if (mask & (1 << i))
            s[i] = '1';
    return s;
}
void check(string s) {
    double old = record;
    consider(s);
    string note = record > old ? "New best. Keep this candidate."
                               : "No improvement. Keep the previous best.";
    if (!tour && total(s, weight) > capacity)
        note = "Reject this subset. It exceeds capacity.";
    show("Evaluate", s, note);
}
void brute() {
    if (tour) {
        string s = "12345";
        do
            check(s);
        while (next_permutation(s.begin(), s.end()));
    } else {
        for (int m = 0; m < 64; m++)
            check(bits(m, 6));
    }
}
void greedy() {
    if (tour) {
        string path;
        int last = 0;
        while (path.size() < 5) {
            int next = -1;
            for (int i = 1; i <= 5; i++) {
                if (path.find('0' + i) != string::npos)
                    continue;
                if (next == -1 || edge(last, i) < edge(last, next))
                    next = i;
                show("Compare", path + char('0' + i),
                     "Distance from " + to_string(last) + " = " +
                         to_string(edge(last, i)) + ". Closest so far is " +
                         to_string(next) + ".");
            }
            path += '0' + next;
            last = next;
            show("Visit", path, "Commit to the nearest unvisited city.");
        }
        consider(path);
    } else {
        vector<int> order = {0, 1, 2, 3, 4, 5};
        auto ratio = [](int i) { return double(value[i]) / weight[i]; };
        sort(order.begin(), order.end(),
             [&](int a, int b) { return ratio(a) > ratio(b); });
        string s = "000000";
        for (int i : order) {
            s[i] = '1';
            bool fits = total(s, weight) <= capacity;
            if (!fits)
                s[i] = '0';
            consider(s);
            show(fits ? "Take" : "Skip", s,
                 "Item " + to_string(i + 1) + " has value per unit " +
                     to_string(ratio(i)) +
                     (fits ? ". It fits." : ". Too heavy for the remaining space."));
        }
    }
}
// Keep a matching solution beside each cost for the replay.
void packDP() {
    int dp[7][21] = {};
    string chosen[7][21];
    for (int c = 0; c <= capacity; c++)
        chosen[0][c] = "000000";
    for (int i = 1; i <= 6; i++) {
        int k = i - 1;
        for (int c = 0; c <= capacity; c++) {
            int skip = dp[i - 1][c];
            dp[i][c] = skip;
            chosen[i][c] = chosen[i - 1][c];
            string note = "Skip = " + to_string(skip) + ". ";
            if (weight[k] <= c) {
                int left = c - weight[k];
                int take = value[k] + dp[i - 1][left];
                note += "Take = " + to_string(value[k]) + " + " +
                        to_string(dp[i - 1][left]) + " = " + to_string(take) + ". ";
                if (take > skip) {
                    dp[i][c] = take;
                    chosen[i][c] = chosen[i - 1][left];
                    chosen[i][c][k] = '1';
                }
            } else
                note += "Item too heavy. ";
            consider(chosen[i][c]);
            show("Item " + to_string(i) + " · capacity " + to_string(c), chosen[i][c],
                 note + (dp[i][c] > skip ? "Take." : "Skip."), 0, {}, i, c, dp[i][c]);
        }
    }
}
// Held-Karp: remove the endpoint, then try each possible previous city.
void tourDP() {
    double dp[32][6] = {};
    string path[32][6];
    for (int mask = 1; mask < 32; mask++) {
        for (int j = 1; j <= 5; j++) {
            int bit = 1 << (j - 1);
            if (!(mask & bit))
                continue;
            int prev = mask - bit;
            double cost = 1e9;
            string note;
            for (int k = 0; k <= 5; k++) {
                if (prev == 0 && k != 0)
                    continue;
                if (prev != 0 && (k == 0 || !(prev & (1 << (k - 1)))))
                    continue;
                double candidate = dp[prev][k] + edge(k, j);
                if (trace)
                    note += "Via " + to_string(k) + " = " + to_string(candidate) + ". ";
                if (candidate < cost) {
                    cost = candidate;
                    path[mask][j] = path[prev][k] + char('0' + j);
                }
            }
            dp[mask][j] = cost;
            show("Set " + bits(mask, 5) + " · end " + to_string(j), path[mask][j],
                 note + "Store the shortest open path.", 0, {}, mask, j - 1, cost);
        }
    }
    for (int j = 1; j <= 5; j++) {
        consider(path[31][j]);
        show("Close tour", path[31][j],
             "Add the return edge from " + to_string(j) +
                 " to 0 and compare full tours.");
    }
}
int draw(int count) { return uniform_int_distribution<int>(0, count - 1)(rng); }
string selectParent(const Population &pop, int gen, string role) {
    int a = draw(8), b = (a + 1 + draw(7)) % 8;
    string winner = fitness(pop[a]) >= fitness(pop[b]) ? pop[a] : pop[b];
    show("Select parent " + role, winner,
         pop[a] + " vs " + pop[b] + ". Higher fitness wins. Parent = " + winner, gen,
         pop);
    return winner;
}
void genetic() {
    rng.seed(seed);
    Population pop;
    for (int i = 0; i < 8; i++) {
        string s = "12345";
        if (tour)
            shuffle(s.begin(), s.end(), rng);
        else
            s = bits(draw(64), 6);
        pop.push_back(s);
        consider(s);
        show("Initialize", s,
             "Generate chromosome " + to_string(i + 1) + " and calculate its fitness.", 0,
             pop);
    }
    for (int g = 1; g <= generations; g++) {
        Population next = {best};
        show("Elitism", best, "Copy the best chromosome into slot 1 unchanged.", g, pop);
        while (next.size() < 8) {
            string a = selectParent(pop, g, "A");
            string b = selectParent(pop, g, "B");
            int n = a.size(), cut = 1 + draw(n - 1);
            string child = a.substr(0, cut);
            if (tour) {
                for (char city : b)
                    if (child.find(city) == string::npos)
                        child += city;
            } else
                child += b.substr(cut);
            show("Crossover", child,
                 "Keep " + a.substr(0, cut) + " from " + a +
                     (tour ? ". Append unused cities from "
                           : ". Append the matching suffix of ") +
                     b + ".",
                 g, pop);
            string before = child;
            if (draw(100) < rate) {
                int i = draw(n);
                if (tour)
                    swap(child[i], child[(i + 1 + draw(n - 1)) % n]);
                else
                    child[i] = child[i] == '0' ? '1' : '0';
            }
            show("Mutation", child,
                 before == child
                     ? "Mutation skipped."
                     : before + " → " + child +
                           (tour ? " · Swap two cities." : " · Flip one bit."),
                 g, pop);
            next.push_back(child);
            consider(child);
            show("Fitness", child,
                 "Evaluate and insert into slot " + to_string(next.size()) +
                     " of the new population.",
                 g, next);
        }
        pop = next;
        show("Generation complete", best, "The new population replaces its parents.", g,
             pop);
    }
}
int main(int argc, char **argv) {
    if (argc != 8)
        return 1;
    tour = string(argv[1]) == "tsp";
    string method = argv[2];
    capacity = stoi(argv[3]);
    generations = stoi(argv[4]);
    rate = stoi(argv[5]);
    seed = stoi(argv[6]);
    trace = string(argv[7]) == "trace";
    if (capacity < 1 || capacity > 20 || generations < 1 || generations > 50)
        return 1;
    auto start = chrono::steady_clock::now();
    int runs = trace ? 1 : 100;
    for (int i = 0; i < runs; i++) {
        best = tour ? "" : "000000";
        record = 0;
        if (method == "ga")
            genetic();
        else if (method == "brute")
            brute();
        else if (method == "greedy")
            greedy();
        else if (method == "dp") {
            if (tour)
                tourDP();
            else
                packDP();
        } else
            return 1;
    }
    double us =
        chrono::duration<double, micro>(chrono::steady_clock::now() - start).count() /
        runs;
    if (trace)
        show("Finished", best, "Return the best solution found.",
             method == "ga" ? generations : 0);
    else {
        long peak = 0;
#ifdef _WIN32
        PROCESS_MEMORY_COUNTERS memory{};
        if (GetProcessMemoryInfo(GetCurrentProcess(), &memory, sizeof(memory)))
            peak = memory.PeakWorkingSetSize / 1024;
#else
        ifstream status("/proc/self/status");
        string key;
        while (status >> key)
            if (key == "VmHWM:") {
                status >> peak;
                break;
            }
#endif
        cout << best << " " << (tour ? 1 / record : record) << " " << us << " " << peak
             << "\n";
    }
}
