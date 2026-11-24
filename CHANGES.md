# Changes made to the provided material, and why

Everything marked **[bug]** was a defect found in the original files; **[inconsistency]** is a mismatch with the project
description or between files; **[new]** is added code. The article/report is NOT included.

## 1. main.cpp (C++ engine)

| # | Type | Change | Why |
|---|------|--------|-----|
| 1 | bug | Compile line now `g++ -std=c++20 -O2 ...` (comment + runner builds it automatically). | The documented command fails: `std::format` and designated initializers need C++20 (g++ >= 13). Without `-O2` timings are not meaningful. |
| 2 | bug | `Bitset::L` initialised (`int L = 0`); `reconstructPath` uses `.at()` instead of `operator[]`. | `visited[current]` silently inserted a default Bitset whose `L` was uninitialised (undefined behaviour) if a key was missing. |
| 3 | bug | BFS marks the initial state as visited. | It was re-generated and re-expanded as an ordinary state, and counted in the statistics. |
| 4 | bug | Greedy rewritten (was roughly O(L^4): 0.12 s at L=64, 1.2 s at L=128, 17 s at L=256, over 100 s at L=512, so L=4096 was out of reach). The heuristic is the same (Hamming distance to the target) but the best of **all** L(L+1)/2 range flips is found in O(L) with prefix sums (maximum-sum sub-range). A slow exhaustive reference (`bestFlipExhaustive`) is kept and asserted equal in the tests. | The original generated every neighbour, copied the Bitset and recomputed two Hamming distances per neighbour; it also moved `currentState` *while* scanning the neighbours, kept a `minSteps` map and accepted ties (`<=`, function named `isCloserToTarget`), which is fragile and made results depend on scan order. Now the choice is deterministic (ties: smallest begin, then smallest end) and the distance strictly decreases, so the loop always ends. |
| 5 | inconsistency | BFS for L <= 26 uses a compact encoding (integer states, XOR masks, flat array that stores the move that discovered each state); the original Bitset/hash-map BFS is kept for larger L with a 1,000,000-state safety limit. Goal test happens when a state is generated. | The original could not solve the **example of the PDF** (L=23): it was still running after 2 minutes and needs GBs of memory. Now it finishes in ~0.4 s. The state limit prevents an out-of-memory crash for large L. |
| 6 | inconsistency | Output is valid JSON: `solutionPath` is an array; new fields `searchTimeMs` (measured inside the engine), `numberOfExpansions`, `terminationReason`. For L > 64 the path lists only operations (not every intermediate 4096-char state). | The path was a `;`-joined string and could reach MBs for large L. |
| 7 | inconsistency | `numberOfStatesExplored` for greedy = neighbours evaluated (expansions x L(L+1)/2); for BFS = distinct states discovered. Stored as `long long`. | The greedy value overflows `int` at L=4096 (8.5e9). Both are "states generated"; BFS removes duplicates, greedy cannot (it evaluates them implicitly). Mention this in the report. |
| 8 | bug | Arguments validated: unknown engine, non-binary or different-length sequences return `{"error": ...}` and exit code 2. `parseArgs` compares `size_t` with `npos`. | Before, an invalid engine printed `{}` with exit 0 and any other character was silently read as `0`. |
| 9 | new | `Bitset::flipBit` (operation "i" of item II-B) and `countDifferences`; `SearchTest` (greedy vs exhaustive, BFS compact/generic/greedy vs closed-form optimum, replay of the solutions). | Item II-B asks for both flip subroutines; tests keep the engine honest. They run on every start (a few ms). |

## 2. runner.py

| # | Type | Change | Why |
|---|------|--------|-----|
| 1 | bug | Removed `args: dict = parseArgs()` as a default parameter. | It was evaluated at import time and crashed when `runConfig.json` did not exist (it is not in the archive). |
| 2 | bug | `'time' 'wall_time_ms'` (missing comma) fixed. | Python concatenated the strings; the outputs contained a key `timewall_time_ms`. |
| 3 | bug | Output of the engine goes to temporary files instead of pipes that nobody read while polling. | With long outputs the engine blocks on a full pipe and the run ends in a false timeout. |
| 4 | bug | Polling with `process.wait(timeout=interval)` and a 2 ms sampling interval (was `sleep(1)`). | Every run lasted >= 1 s (the saved outputs show ~1006 ms for a 7-bit instance) and peak memory was sampled once at process start (8192 bytes). Memory is still sampled, so values below ~4 MB are the process baseline. |
| 5 | bug | Failure counting: `if (result is None or result is False) and ...` could never be true (and would crash on `None`). A run now fails if its status is not `completed` or no solution was found. | Failed runs were never counted in the summary. |
| 6 | bug | Timeouts/errors no longer raise `KeyError` (`engineOutput['isSolutionFound']`) and are saved (`status: timeout/error`). | Timeouts, which are precisely the BFS behaviour that the plot must show, were lost. |
| 7 | inconsistency | Output now contains `solutionPath` (the sequence of operations) and the optimal cost. | Item II-C/D requires returning the sequence of operations and the cost; the output files only had metrics. |
| 8 | inconsistency | The JSON schema is actually used (it was commented out) and now requires `^[01]+$` and equal lengths. `f"{args["engine"]}"` (needs Python 3.12) replaced; unused `DEFAULT_OUTPUT`/CPU-percent code removed. | Portability and validation. |
| 9 | new | CLI options, automatic compilation, `--experiment` (item II-E), skipping BFS for larger L once every instance of one L failed (`status: skipped`). | Hopeless BFS runs would only burn the 20 s timeout 10 x 8 more times. |

## 3. seeder.py
* **[bug]** An invalid strategy answer was accepted and crashed later; "Maximum lenght" typo. Now it asks again.
* **[new]** `createSubject`, `generateExperiment` and a command line (`--experiment --pairs --lengths --seed`). Default lengths: 2,4,...,24 (dense where BFS still finishes) then 32,64,...,4096. I read "L = 2, 4, ..., 4096" as powers of two beyond 32; pass `--lengths` to change it.
* `subjects/sequenceTest2.json` is the instance of the PDF.

## 4. New files
* `gradient.py` (Part III) - fuzzy mapping x_k in [0,1], L(x), gradient descent, transformation sequence (difference vectors), transformation weights z (smooth `square` / non-smooth `abs`), cost C(z) (smooth `l2` / non-smooth `l1`, zero padded), J = L + lambda C with the chain rule, discretisation of the trajectory into range flips, numerical gradient check (`--check`), and all experiments of III-C/III-D.
* `plotter.py` - statistics (`data/summary.csv`, LaTeX table) and figures (PNG + PDF).

## 5. Findings worth putting in the report (from the runs in `output/`)
* **Optimal cost has a closed form**: number of blocks of consecutive mismatching bits. Greedy with the Hamming heuristic always picks a maximum-sum sub-range, which starts and ends at a mismatch and covers whole blocks, so each step removes exactly one block: **greedy is optimal here** (checked against BFS and exhaustively for L <= 12; BFS = greedy cost in every instance of the experiment). The heuristic is not admissible in general (one move can fix many bits), which is why this is a property of the problem, not of the heuristic.
* BFS example of the PDF: cost 5, 2.68e6 states, ~0.4 s; greedy: cost 5, 1380 neighbours evaluated, 0.005 ms. BFS finishes up to L=24 (~3 s, 80 MB) and exceeds the limit at L=32; greedy handles L=4096 in ~16 ms (cost ~ L/4).
* Gradient: the error is multiplied by (1-2 eta) each step, so eta=1/2 converges in one step, eta>1/2 makes x_k negative (x=1, y=0: 1-2eta), eta=1 oscillates forever, eta>1 diverges.
* lambda > 0 (item III-D): fewer iterations (for a stable eta), fewer simultaneously active blocks per iteration, **but** the rounded trajectory needs more range flips than optimal (7 vs 5 on the PDF instance): the penalty shrinks block edges faster than their interior, so blocks are erased from the borders (e.g. block 20-22 flips as {20},{22}, then {21}). Larger lambda also shrinks the stable eta range (lambda=5 diverges with eta=0.1), and the non-smooth l1 cost with z=abs does not reach the tolerance with a constant step (sub-gradient chattering). These are measured results for my choice of z and C; discuss them as such.

## Limitations
* Peak memory is sampled (2 ms), so it is approximate for fast runs. Greedy `numberOfStatesExplored` counts implicitly evaluated neighbours.
* Only one run per (L, algorithm, instance); timings depend on the machine.
