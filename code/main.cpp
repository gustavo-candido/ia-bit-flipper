// Description:
// CLI application to find the minimum number of bit-flip operations required
// to transform an initial binary sequence into a target binary sequence.
// Two classic search strategies are available: BFS (optimal) and Greedy.
//
// COMPILATION (requires C++20 because of <format> and designated initializers,
// so g++ >= 13 is needed; -O2 is recommended for meaningful time measurements):
// From the project root directory ('/'), execute:
// g++ -std=c++20 -O2 code/main.cpp -o build/main.exe
//
// STANDALONE EXECUTION:
// The application is primarily designed to be executed through the runner.py
// script. However, it can also be executed independently using:
//
// ./build/main.exe initialSequence=A targetSequence=B engine=bfs
//
// PARAMETERS:
// initialSequence  - The initial binary sequence (no quotes required).
// targetSequence   - The desired binary sequence (no quotes required).
// engine           - bfs or greedy (no quotes required).
//
// NOTE:
// Parameters can be provided in any order.
//
// OUTPUT:
// A single JSON object printed to stdout. Exit code is 0 on success and 2 if
// the parameters are invalid (the JSON then contains an "error" field).
//
// DESIGN NOTES:
// - Cost model: flipping 1 bit costs 1 and flipping n consecutive bits costs 1,
//   therefore a solution cost is simply the number of operations.
// - BFS uses a compact encoding (one machine word per state and flat arrays)
//   when L <= BFS_COMPACT_MAX_LENGTH, and the generic Bitset/hash-map version
//   otherwise (guarded by a state limit so that it can never exhaust memory).
// - Greedy uses the Hamming distance to the target as heuristic and, at each
//   step, picks the best of ALL the L(L+1)/2 range flips. The best range is
//   found in O(L) with prefix sums instead of materialising every neighbour.
#include <bits/stdc++.h>
#include <cassert>
using namespace std;

class Bitset
{
public:
    /**
     * @brief A simple implementation of a Bitset using a vector of bools.
     *
     * @param size The size of the Bitset.
     */
    vector<bool> bits;

    /**
     * @brief The size of the Bitset.
     *
     */
    int L = 0;

    Bitset() = default;

    /**
     * @brief Construct a Bitset with a specified size.
     *
     * @param size The size of the Bitset.
     */
    Bitset(int size) : bits(size), L(size) {}

    /**
     * @brief Construct a Bitset from a string of '0' and '1' characters.
     *
     * @param s The string representing the Bitset.
     */
    Bitset(string s) : bits(s.size()), L(s.size())
    {
        for (int i = 0; i < (int)s.size(); ++i)
        {
            bits[i] = (s[i] == '1');
        }
    }

    /**
     * @brief Check if two Bitsets are equal.
     *
     * @param other The other Bitset to compare with.
     * @return true if the Bitsets are equal, false otherwise.
     */
    bool operator==(const Bitset &other) const
    {
        return bits == other.bits;
    }

    /**
     * @brief Flip a single bit (operation of type "i" of the project: cost 1).
     *
     * @param index The index of the bit to flip.
     */
    void flipBit(int index)
    {
        if (index < 0 || index >= L)
        {
            cerr << format("Bitset::Error::flipBit: Index ({}) is out of range [0, {})", index, L) << endl;
            return;
        }

        bits[index] = !bits[index];
    }

    /**
     * @brief Flip bits in a range [max(0, begin), min(_size, end)) (true becomes false, false becomes true).
     *        Operation of type "ii" of the project: n consecutive bits, cost 1.
     *
     * @param begin The starting index of the range.
     * @param end The ending index of the range.
     */
    void flipRangeClamp(int begin, int end)
    {
        if (end < begin)
        {
            cerr << format("Bitset::Error::flipRangeClamp: End index ({}) cannot be less than begin index ({})", end, begin) << endl;
            return;
        }

        begin = max(0, begin);
        end = min(static_cast<int>(L), end);

        for (int i = begin; i < end; ++i)
        {
            bits[i] = !bits[i];
        }
    }

    /**
     * @brief Number of positions in which this Bitset differs from another one (Hamming distance).
     *
     * @param other The other Bitset (must have the same size).
     */
    int countDifferences(const Bitset &other) const
    {
        int differences = 0;
        for (int i = 0; i < L; ++i)
        {
            differences += (bits[i] != other.bits[i]);
        }
        return differences;
    }

    /**
     * @brief Print the Bitset as a string of '0' and '1' characters.
     */
    void print() const
    {
        cout << toString() << endl;
    }

    string toString() const
    {
        string s = "";
        for (bool bit : bits)
        {
            s += (bit ? '1' : '0');
        }
        return s;
    }
};

namespace std
{
    template <>
    struct hash<Bitset>
    {
        size_t operator()(const Bitset &bitset) const noexcept
        {
            size_t seed = bitset.L;

            for (bool bit : bitset.bits)
            {
                seed ^= static_cast<size_t>(bit) + 0x9e3779b97f4a7c15ULL + (seed << 6) + (seed >> 2);
            }

            return seed;
        }
    };

}

/**
 * @brief A flip operation over the half-open range [begin, end).
 *        A range with end - begin == 1 is a single bit flip. Both cost 1.
 */
struct FlipRange
{
    int begin;
    int end;
};

// Largest L for which the intermediate states are printed in solutionPath
// (for longer sequences only the operations are printed to keep the output small).
const int PATH_STATE_MAX_LENGTH = 64;

// Largest L handled by the compact BFS (2^L states are stored in a flat array).
const int BFS_COMPACT_MAX_LENGTH = 26;

// Safety net of the generic BFS: it gives up after discovering this many states.
const size_t BFS_GENERIC_STATE_LIMIT = 1000000;

struct SearchMetrics
{
    bool isSolutionFound;
    int solutionCost;
    long long numberOfStatesExplored;
    long long numberOfExpansions;
    string terminationReason;
    vector<FlipRange> solutionMoves;
    vector<string> solutionPath;

    void print() const
    {
        cout << "\"isSolutionFound\": \"" << (isSolutionFound ? "Yes" : "No") << "\", ";
        cout << "\"terminationReason\": \"" << terminationReason << "\", ";
        cout << "\"solutionCost\": " << solutionCost << ", ";
        cout << "\"numberOfStatesExplored\": " << numberOfStatesExplored << ", ";
        cout << "\"numberOfExpansions\": " << numberOfExpansions << ", ";
        cout << "\"solutionPath\": [";
        for (size_t i = 0; i < solutionPath.size(); ++i)
        {
            cout << (i > 0 ? ", " : "") << "\"" << solutionPath[i] << "\"";
        }
        cout << "]";
    }
};

SearchMetrics makeFailure(const string &reason, long long statesExplored = 0, long long expansions = 0)
{
    return SearchMetrics{
        .isSolutionFound = false,
        .solutionCost = -1,
        .numberOfStatesExplored = statesExplored,
        .numberOfExpansions = expansions,
        .terminationReason = reason,
        .solutionMoves = {},
        .solutionPath = {}};
}

/**
 * @brief Closed form of the optimal cost: the number of maximal blocks of
 *        consecutive mismatching positions. Every range flip changes at most two
 *        "boundaries" of the mismatch pattern and each block has two of them,
 *        hence blocks is a lower bound and flipping block by block achieves it.
 *        It is used as an oracle in the tests (and by plotter.py).
 */
int optimalCostByBlocks(const string &initialSequence, const string &targetSequence)
{
    int blocks = 0;
    bool inside = false;
    for (size_t i = 0; i < initialSequence.size(); ++i)
    {
        bool mismatch = initialSequence[i] != targetSequence[i];
        if (mismatch && !inside)
        {
            blocks++;
        }
        inside = mismatch;
    }
    return blocks;
}

/**
 * @brief Describe the sequence of moves in a human readable way.
 */
vector<string> buildPath(
    const string &initialSequence,
    const string &targetSequence,
    const vector<FlipRange> &moves)
{
    vector<string> path;
    Bitset current(initialSequence);
    bool printStates = current.L <= PATH_STATE_MAX_LENGTH;

    path.push_back(format("Start from: {}", initialSequence));

    for (const FlipRange &move : moves)
    {
        current.flipRangeClamp(move.begin, move.end);

        string description = (move.end - move.begin == 1)
                                 ? format("Flip bit at index {}", move.begin)
                                 : format("Flip bits index from {} to {}", move.begin, move.end - 1);

        path.push_back(printStates ? description + ": " + current.toString() : description);
    }

    path.push_back(format("Achieve target: {}", targetSequence));

    return path;
}

SearchMetrics makeSuccess(
    const string &initialSequence,
    const string &targetSequence,
    vector<FlipRange> moves,
    long long statesExplored,
    long long expansions)
{
    return SearchMetrics{
        .isSolutionFound = true,
        .solutionCost = (int)moves.size(),
        .numberOfStatesExplored = statesExplored,
        .numberOfExpansions = expansions,
        .terminationReason = "solved",
        .solutionMoves = moves,
        .solutionPath = buildPath(initialSequence, targetSequence, moves)};
}

/**
 * @brief Recover the sequence of moves from a child -> parent map (generic BFS).
 */
vector<FlipRange> reconstructMoves(
    const unordered_map<Bitset, Bitset> &visited,
    const Bitset &initialBitset,
    const Bitset &targetBitset)
{
    vector<FlipRange> moves;
    Bitset current = targetBitset;

    while (!(current == initialBitset))
    {
        const Bitset previous = visited.at(current);
        int first = -1;
        int last = -1;

        for (int i = 0; i < current.L; ++i)
        {
            if (current.bits[i] != previous.bits[i])
            {
                if (first == -1)
                {
                    first = i;
                }
                last = i;
            }
        }

        moves.push_back({first, last + 1});
        current = previous;
    }

    reverse(moves.begin(), moves.end());

    return moves;
}

/**
 * @brief Generic BFS over Bitset states (any length L). Memory hungry: it is
 *        only useful when the optimal cost is small or L is small.
 */
SearchMetrics bfsGeneric(const string &initialSequence, const string &targetSequence)
{
    Bitset initialBitset(initialSequence);
    Bitset targetBitset(targetSequence);
    unordered_map<Bitset, Bitset> visited;
    struct State
    {
        Bitset bitset;
        int stepsCount;
    };
    queue<State> q;
    long long expansions = 0;

    if (initialBitset == targetBitset)
    {
        return makeSuccess(initialSequence, targetSequence, {}, 1, 0);
    }

    visited[initialBitset] = initialBitset;
    q.push({initialBitset, 0});

    while (q.size() > 0)
    {
        auto [currentBitset, stepsCount] = q.front();
        q.pop();
        expansions++;

        for (int i = 0; i < currentBitset.L; ++i)
        {
            for (int j = i + 1; j <= currentBitset.L; ++j)
            {
                Bitset newBitset = currentBitset;
                newBitset.flipRangeClamp(i, j);

                if (visited.count(newBitset) > 0)
                {
                    continue;
                }

                visited[newBitset] = currentBitset;

                // Goal test when generating: with unit costs the first time the
                // target is generated already happens at its optimal depth.
                if (newBitset == targetBitset)
                {
                    return makeSuccess(
                        initialSequence, targetSequence,
                        reconstructMoves(visited, initialBitset, targetBitset),
                        (long long)visited.size(), expansions);
                }

                if (visited.size() >= BFS_GENERIC_STATE_LIMIT)
                {
                    return makeFailure("stateLimitReached", (long long)visited.size(), expansions);
                }

                q.push({newBitset, stepsCount + 1});
            }
        }
    }

    return makeFailure("exhausted", (long long)visited.size(), expansions);
}

/**
 * @brief BFS for L <= BFS_COMPACT_MAX_LENGTH. A state is an unsigned integer
 *        (bit k of the integer is the k-th bit of the sequence) and a flip is a
 *        XOR with a precomputed mask. For every state we only store which
 *        range flip discovered it, which is enough to rebuild the path.
 */
SearchMetrics bfsCompact(const string &initialSequence, const string &targetSequence)
{
    const int L = initialSequence.size();
    const uint16_t UNSEEN = 0xFFFF;
    const uint16_t ROOT = 0xFFFE;

    auto encode = [](const string &s)
    {
        uint32_t value = 0;
        for (size_t i = 0; i < s.size(); ++i)
        {
            if (s[i] == '1')
            {
                value |= (uint32_t(1) << i);
            }
        }
        return value;
    };

    const uint32_t start = encode(initialSequence);
    const uint32_t goal = encode(targetSequence);

    if (start == goal)
    {
        return makeSuccess(initialSequence, targetSequence, {}, 1, 0);
    }

    vector<FlipRange> ranges;
    vector<uint32_t> masks;
    for (int i = 0; i < L; ++i)
    {
        for (int j = i + 1; j <= L; ++j)
        {
            ranges.push_back({i, j});
            masks.push_back(((uint32_t(1) << (j - i)) - 1) << i);
        }
    }

    vector<uint16_t> discoveredBy(size_t(1) << L, UNSEEN);
    vector<uint32_t> frontier = {start};
    vector<uint32_t> nextFrontier;
    discoveredBy[start] = ROOT;
    long long discovered = 1;
    long long expansions = 0;

    while (!frontier.empty())
    {
        nextFrontier.clear();

        for (uint32_t state : frontier)
        {
            expansions++;

            for (size_t m = 0; m < masks.size(); ++m)
            {
                uint32_t neighbour = state ^ masks[m];

                if (discoveredBy[neighbour] != UNSEEN)
                {
                    continue;
                }

                discoveredBy[neighbour] = (uint16_t)m;
                discovered++;

                if (neighbour == goal)
                {
                    vector<FlipRange> moves;
                    uint32_t current = goal;
                    while (current != start)
                    {
                        uint16_t used = discoveredBy[current];
                        moves.push_back(ranges[used]);
                        current ^= masks[used];
                    }
                    reverse(moves.begin(), moves.end());

                    return makeSuccess(initialSequence, targetSequence, moves, discovered, expansions);
                }

                nextFrontier.push_back(neighbour);
            }
        }

        frontier.swap(nextFrontier);
    }

    return makeFailure("exhausted", discovered, expansions);
}

SearchMetrics bfs(string initialSequence, string targetSequence)
{
    if (initialSequence.size() != targetSequence.size())
    {
        cerr << "Error: Initial and target sequences must be of the same length." << endl;
        return makeFailure("invalidInput");
    }

    if ((int)initialSequence.size() <= BFS_COMPACT_MAX_LENGTH)
    {
        return bfsCompact(initialSequence, targetSequence);
    }

    return bfsGeneric(initialSequence, targetSequence);
}

struct BestFlip
{
    int begin;
    int end;
    int gain;
};

/**
 * @brief Heuristic h(s) = Hamming distance between s and the target. A range
 *        flip over [i, j) changes h by -(mismatches in [i, j)) + (matches in [i, j)),
 *        so its gain (decrease of h) is P[j] - P[i], where P is the prefix sum of
 *        +1 (mismatching bit) and -1 (matching bit). The neighbour with the lowest
 *        h is therefore the maximum sum sub-range, which is found in O(L).
 *        Ties are broken by the smallest begin and then by the smallest end.
 */
BestFlip bestFlipByPrefixSums(const Bitset &current, const Bitset &target)
{
    const int L = current.L;
    vector<int> prefix(L + 1, 0);
    for (int k = 0; k < L; ++k)
    {
        prefix[k + 1] = prefix[k] + (current.bits[k] != target.bits[k] ? 1 : -1);
    }

    vector<int> suffixMax(L + 2, INT_MIN);
    for (int k = L; k >= 0; --k)
    {
        suffixMax[k] = max(prefix[k], suffixMax[k + 1]);
    }

    int bestGain = INT_MIN;
    for (int i = 0; i < L; ++i)
    {
        bestGain = max(bestGain, suffixMax[i + 1] - prefix[i]);
    }

    for (int i = 0; i < L; ++i)
    {
        if (suffixMax[i + 1] - prefix[i] != bestGain)
        {
            continue;
        }
        for (int j = i + 1; j <= L; ++j)
        {
            if (prefix[j] - prefix[i] == bestGain)
            {
                return {i, j, bestGain};
            }
        }
    }

    return {0, 0, 0};
}

/**
 * @brief Reference implementation that really generates the L(L+1)/2 neighbours
 *        and measures their Hamming distance. O(L^3), only used by the tests.
 */
BestFlip bestFlipExhaustive(const Bitset &current, const Bitset &target)
{
    BestFlip best = {0, 0, INT_MIN};
    int currentDistance = current.countDifferences(target);

    for (int i = 0; i < current.L; ++i)
    {
        for (int j = i + 1; j <= current.L; ++j)
        {
            Bitset neighbour = current;
            neighbour.flipRangeClamp(i, j);
            int gain = currentDistance - neighbour.countDifferences(target);

            if (gain > best.gain)
            {
                best = {i, j, gain};
            }
        }
    }

    return best;
}

SearchMetrics greedySearch(string initialSequence, string targetSequence)
{
    if (initialSequence.size() != targetSequence.size())
    {
        cerr << "Error: Initial and target sequences must be of the same length." << endl;
        return makeFailure("invalidInput");
    }

    Bitset currentBitset(initialSequence);
    Bitset targetBitset(targetSequence);
    vector<FlipRange> moves;
    long long statesExplored = 0;
    long long expansions = 0;
    const long long neighboursPerState = (long long)currentBitset.L * (currentBitset.L + 1) / 2;

    while (!(currentBitset == targetBitset))
    {
        BestFlip best = bestFlipByPrefixSums(currentBitset, targetBitset);
        expansions++;
        statesExplored += neighboursPerState;

        // The distance must strictly decrease, otherwise the search is stuck
        // in a local minimum (cannot happen here: flipping a single mismatching
        // bit always has gain 1) and the loop would never end.
        if (best.gain <= 0)
        {
            return makeFailure("localMinimum", statesExplored, expansions);
        }

        currentBitset.flipRangeClamp(best.begin, best.end);
        moves.push_back({best.begin, best.end});
    }

    return makeSuccess(initialSequence, targetSequence, moves, statesExplored, expansions);
}

class SearchTest
{
public:
    static void runTests()
    {
        testBestFlipMatchesExhaustive();
        clog << "✅ Greedy best-flip (prefix sums) tests passed." << endl;
        testSearchesAgainstOracle();
        clog << "✅ BFS / Greedy cost tests passed." << endl;
    }

private:
    static string randomSequence(mt19937 &rng, int length)
    {
        string s(length, '0');
        for (char &c : s)
        {
            c = (rng() & 1) ? '1' : '0';
        }
        return s;
    }

    static void testBestFlipMatchesExhaustive()
    {
        mt19937 rng(12345);
        for (int trial = 0; trial < 200; ++trial)
        {
            int length = 1 + rng() % 24;
            Bitset a(randomSequence(rng, length));
            Bitset b(randomSequence(rng, length));
            if (a == b)
            {
                continue;
            }
            BestFlip fast = bestFlipByPrefixSums(a, b);
            BestFlip slow = bestFlipExhaustive(a, b);
            assert(fast.gain == slow.gain);
            assert(fast.begin == slow.begin && fast.end == slow.end);
        }
    }

    static void testSearchesAgainstOracle()
    {
        mt19937 rng(54321);
        for (int trial = 0; trial < 60; ++trial)
        {
            int length = 1 + rng() % 9;
            string a = randomSequence(rng, length);
            string b = randomSequence(rng, length);
            int optimal = optimalCostByBlocks(a, b);

            SearchMetrics compact = bfsCompact(a, b);
            SearchMetrics generic = bfsGeneric(a, b);
            SearchMetrics greedy = greedySearch(a, b);

            assert(compact.solutionCost == optimal);
            assert(generic.solutionCost == optimal);
            assert(greedy.solutionCost == optimal);

            for (const SearchMetrics *m : {&compact, &generic, &greedy})
            {
                Bitset replay(a);
                for (const FlipRange &move : m->solutionMoves)
                {
                    replay.flipRangeClamp(move.begin, move.end);
                }
                assert(replay == Bitset(b));
            }
        }
    }
};

class BitsetTest
{
public:
    static void runTests()
    {
        testEquality();
        clog << "✅ Equality tests passed" << endl;
        testFlip();
        clog << "✅ Flip tests passed." << endl;
    }

private:
    static void testEquality()
    {
        Bitset b1("1100");
        Bitset b2("1100");
        Bitset b3("1010");
        assert(b1 == b2);
        assert(!(b1 == b3));
    }

    static void testFlip()
    {
        Bitset b("010101");
        b.flipRangeClamp(0, 6);
        assert(b == Bitset("101010"));
        b.flipRangeClamp(-1, 7);
        assert(b == Bitset("010101"));
        b.flipBit(0);
        assert(b == Bitset("110101"));
        assert(b.countDifferences(Bitset("010101")) == 1);
    }
};

pair<string, string> parseArgs(string arg)
{
    size_t equalPosition = arg.find('=');

    if (equalPosition == std::string::npos)
    {
        cerr << format("ParseArgs::Error: Arg \'({})\' cannot be parsed in format \'Key=Value\'", arg) << endl;
        return {"", ""};
    }

    string key = arg.substr(0, equalPosition);
    string value = arg.substr(equalPosition + 1);

    return {key, value};
}

bool isBinaryString(const string &s)
{
    return !s.empty() && all_of(s.begin(), s.end(), [](char c)
                                { return c == '0' || c == '1'; });
}

int main(int argc, char *argv[])
{
    BitsetTest::runTests();
    SearchTest::runTests();

    map<string, string> args;

    for (int i = 1; i < argc; i++)
    {
        auto [key, value] = parseArgs(argv[i]);
        args[key] = value;
    }

    string engine = args["engine"];
    string initialSequence = args["initialSequence"];
    string targetSequence = args["targetSequence"];

    if (engine != "bfs" && engine != "greedy")
    {
        cout << "{\"error\": \"engine must be 'bfs' or 'greedy'\"}" << endl;
        return 2;
    }

    if (!isBinaryString(initialSequence) || !isBinaryString(targetSequence))
    {
        cout << "{\"error\": \"initialSequence and targetSequence must be non-empty strings of 0 and 1\"}" << endl;
        return 2;
    }

    if (initialSequence.size() != targetSequence.size())
    {
        cout << "{\"error\": \"initialSequence and targetSequence must have the same length\"}" << endl;
        return 2;
    }

    cout << "{";

    auto startedAt = chrono::steady_clock::now();
    SearchMetrics metrics = (engine == "greedy")
                                ? greedySearch(initialSequence, targetSequence)
                                : bfs(initialSequence, targetSequence);
    double searchTimeMs = chrono::duration<double, milli>(chrono::steady_clock::now() - startedAt).count();

    cout << "\"engine\": \"" << engine << "\", ";
    cout << "\"searchTimeMs\": " << fixed << setprecision(4) << searchTimeMs << ", ";
    metrics.print();

    cout << "}" << endl;

    return 0;
}
