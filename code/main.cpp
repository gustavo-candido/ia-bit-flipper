// Description:
// CLI application to find the minimum number of bit-flip operations required
// to transform an initial binary sequence into a target binary sequence.
//
// COMPILATION:
// From the project root directory ('/'), execute:
// g++ code/main.cpp -o build/main.exe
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
    int L;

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
        for (int i = 0; i < s.size(); ++i)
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
     * @brief Flip bits in a range [max(0, begin), min(_size, end)) (true becomes false, false becomes true).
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
     * @brief Print the Bitset as a string of '0' and '1' characters.
     */
    void print() const
    {
        string s = "";
        for (bool bit : bits)
        {
            s += (bit ? '1' : '0');
        }
        cout << s << endl;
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
    }
};

vector<string> reconstructPath(
    unordered_map<Bitset, Bitset> &visited,
    const string &initialSequence,
    const string &targetSequence)
{
    vector<string> path;
    Bitset current(targetSequence);
    path.push_back(format("Achieve target: {}", targetSequence));

    while (current.toString() != initialSequence)
    {
        Bitset nxt = visited[current];
        pair<int, int> flippedRange = {-1, -1};

        for (int i = 0; i < current.L; ++i)
        {
            if (current.bits[i] == nxt.bits[i])
            {
                continue;
            }
            flippedRange.first = i;
            break;
        }

        for (int i = current.L - 1; i >= 0; --i)
        {
            if (current.bits[i] == nxt.bits[i])
            {
                continue;
            }
            flippedRange.second = i;
            break;
        }

        path.push_back(
            (flippedRange.first == flippedRange.second)
                ? format("Flip bit at index {}: {}", flippedRange.first, current.toString())
                : format("Flip bits index from {} to {}: {}", flippedRange.first, flippedRange.second, current.toString()));

        current = nxt;
    }
    
    path.push_back(format("Start from: {}", initialSequence));
    reverse(path.begin(), path.end());

    return path;
}

struct SearchMetrics
{
    bool isSolutionFound;
    int solutionCost;
    int numberOfStatesExplored;
    vector<string> solutionPath;

    void print() const
    {
        cout << "\"isSolutionFound\": \"" << (isSolutionFound ? "Yes" : "No") << "\", ";
        cout << "\"solutionCost\": " << solutionCost << ", ";
        cout << "\"numberOfStatesExplored\": " << numberOfStatesExplored << ", ";
        cout << "\"solutionPath\": \"";
        for (const auto &step : solutionPath)
        {
            cout << step << "; ";
        }
        cout << "\"";
    }
};

SearchMetrics bfs(string initialSequence, string targetSequence)
{
    if (initialSequence.size() != targetSequence.size())
    {
        cerr << "Error: Initial and target sequences must be of the same length." << endl;
        return SearchMetrics{
            .isSolutionFound = false,
            .solutionCost = -1,
            .numberOfStatesExplored = 0,
            .solutionPath = {}};
    }

    Bitset initialBitset(initialSequence);
    Bitset targetBitset(targetSequence);
    unordered_map<Bitset, Bitset> visited;
    struct State
    {
        Bitset bitset;
        int stepsCount;
    };
    queue<State> q;

    q.push({initialBitset, 0});

    while (q.size() > 0)
    {
        auto [currentBitset, stepsCount] = q.front();
        q.pop();

        if (currentBitset == targetBitset)
        {
            vector<string> path = reconstructPath(visited, initialSequence, targetSequence);
            return SearchMetrics{
                .isSolutionFound = true,
                .solutionCost = stepsCount,
                .numberOfStatesExplored = (int)visited.size(),
                .solutionPath = path};
        }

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
                q.push({newBitset, stepsCount + 1});
            }
        }
    }

    return SearchMetrics{
        .isSolutionFound = false,
        .solutionCost = -1,
        .numberOfStatesExplored = (int)visited.size(),
        .solutionPath = {}};
}

bool isCloserToTarget(const Bitset &candidateA, const Bitset &candidateB, const Bitset &target)
{
    int distanceA = 0;
    int distanceB = 0;

    for (int i = 0; i < candidateA.L; ++i)
    {
        if (candidateA.bits[i] != target.bits[i])
        {
            distanceA++;
        }
        if (candidateB.bits[i] != target.bits[i])
        {
            distanceB++;
        }
    }

    return distanceA <= distanceB;
}

SearchMetrics greedySearch(string initialSequence, string targetSequence)
{
    if (initialSequence.size() != targetSequence.size())
    {
        cerr << "Error: Initial and target sequences must be of the same length." << endl;
        return SearchMetrics{
            .isSolutionFound = false,
            .solutionCost = -1,
            .numberOfStatesExplored = 0,
            .solutionPath = {}};
    }

    Bitset initialBitset(initialSequence);
    Bitset targetBitset(targetSequence);
    unordered_map<Bitset, Bitset> parent;
    struct State
    {
        Bitset bitset;
        int stepsCount;
    };
    unordered_map<Bitset, int> minSteps;

    State currentState = State(initialBitset, 0);

    while (currentState.bitset != targetBitset)
    {
        auto [currentBitset, stepsCount] = currentState;

        for (int i = 0; i < currentBitset.L; ++i)
        {
            for (int j = i + 1; j <= currentBitset.L; ++j)
            {
                Bitset newBitset = currentBitset;
                newBitset.flipRangeClamp(i, j);

                if (minSteps.count(newBitset) > 0 && minSteps[newBitset] <= stepsCount + 1)
                {
                    continue;
                }

                parent[newBitset] = currentBitset;
                minSteps[newBitset] = stepsCount + 1;

                if (isCloserToTarget(newBitset, currentState.bitset, targetBitset))
                {
                    currentState = State(newBitset, stepsCount + 1);
                }
            }
        }
    }

    bool solutionFound = currentState.bitset == targetBitset;
    vector<string> path = solutionFound ? reconstructPath(parent, initialSequence, targetSequence) : vector<string>();

    return SearchMetrics{
        .isSolutionFound = solutionFound,
        .solutionCost = solutionFound ? currentState.stepsCount : -1,
        .numberOfStatesExplored = (int)minSteps.size(),
        .solutionPath = path};
}

pair<string, string> parseArgs(string arg)
{
    int equalPosition = arg.find('=');

    if (equalPosition == std::string::npos)
    {
        cerr << format("ParseArgs::Error: Arg \'({})\' cannot be parsed in format \'Key=Value\'", arg) << endl;
        return {"", ""};
    }

    string key = arg.substr(0, equalPosition);
    string value = arg.substr(equalPosition + 1);

    return {key, value};
}

int main(int argc, char *argv[])
{
    BitsetTest::runTests();

    map<string, string> args;

    for (int i = 1; i < argc; i++)
    {
        auto [key, value] = parseArgs(argv[i]);
        args[key] = value;
    }

    string engine = args["engine"];
    string initialSequence = args["initialSequence"];
    string targetSequence = args["targetSequence"];

    cout << "{";

    if (engine == "greedy")
    {
        cout << "\"engine\": \"greedy\", ";
        SearchMetrics greedySearchMetrics = greedySearch(initialSequence, targetSequence);
        greedySearchMetrics.print();
    }
    else if (engine == "bfs")
    {
        cout << "\"engine\": \"bfs\", ";
        SearchMetrics bfsMetrics = bfs(initialSequence, targetSequence);
        bfsMetrics.print();
    }

    cout << "}";

}