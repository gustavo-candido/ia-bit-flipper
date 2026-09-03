#include <bits/stdc++.h>
#include <cassert>
using namespace std;

class XorHash
{
public:
    /**
     * @brief Vector of unique hash seeds.
     */
    vector<unsigned long long> HashUniqueSeeds;

    /**
     * @brief Table for i^j hash memoization.
     */
    vector<vector<unsigned long long>> XorHashTable;

    /**
     * @brief Hash table to map the XOR hash value to the corresponding indexes (i, j).
     */
    unordered_map<unsigned long long, pair<int, int>> XorHashTableToIndexes;

    /**
     * @brief The size of the Bitset.
     */
    int L;

    XorHash(int size) : L(size)
    {
        generateRandomHashUniqueSeeds();
    }

    /**
     * @brief The size of the Bitset.
     */
    void generateRandomHashUniqueSeeds()
    {
        mt19937_64 rng(static_cast<unsigned long long>(chrono::steady_clock::now().time_since_epoch().count()));
        uniform_int_distribution<unsigned long long> dist(
            numeric_limits<unsigned long long>::min(),
            numeric_limits<unsigned long long>::max());

        unordered_set<unsigned long long> uniqueSeeds;

        while (uniqueSeeds.size() < static_cast<size_t>(L))
        {
            unsigned long long seed = dist(rng);
            uniqueSeeds.insert(seed);
        }

        HashUniqueSeeds.assign(uniqueSeeds.begin(), uniqueSeeds.end()); 

        generateXorHashTable();
    }

    /**
     * @brief Generate the XOR hash table for all pairs (i, j).
     */
    void generateXorHashTable()
    {
        XorHashTable.resize(L, vector<unsigned long long>(L, 0));

        for (int i = 0; i < L; ++i)
        {
            for (int j = 0; j < L; ++j)
            {
                XorHashTable[i][j] = HashUniqueSeeds[i] ^ HashUniqueSeeds[j];
                XorHashTableToIndexes[XorHashTable[i][j]] = {i, j};
            }
        }
    }

    /**
     * @brief Compute the hash value for a given bitset string.
     *
     * @param bitsetString The string representation of the bitset.
     * @return The computed hash value.
     */
    unsigned long long hash (string bitsetString)
    {
        unsigned long long hashValue = 0;
        for (int i = 0; i < L; ++i)
        {
            if (bitsetString[i] == '1')
            {
                hashValue ^= HashUniqueSeeds[i];
            }
        }
        return hashValue;
    }
};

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
    Bitset(int size) : bits(size), L(size)
    {
    }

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
        cout << "✅ Equality tests passed" << endl;
        testFlip();
        cout << "✅ Flip tests passed." << endl;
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
        cout << "Solution Found: " << (isSolutionFound ? "Yes" : "No") << endl;
        cout << "Solution Cost: " << solutionCost << endl;
        cout << "Number of States Explored: " << numberOfStatesExplored << endl;
        cout << "Solution Path: " << endl;
        for (const auto &step : solutionPath)
        {
            cout << step << endl;
        }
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

    return distanceA >= distanceB;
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

    auto cmp = [&](const State &a, const State &b)
    {
        return isCloserToTarget(a.bitset, b.bitset, targetBitset);
    };

    priority_queue<State, vector<State>, decltype(cmp)> pq(cmp);

    pq.push({initialBitset, 0});

    while (pq.size() > 0)
    {
        cout << "States explored: " << minSteps.size() << endl;
        auto [currentBitset, stepsCount] = pq.top();
        pq.pop();

        if (currentBitset == targetBitset)
        {
            vector<string> path = reconstructPath(parent, initialSequence, targetSequence);
            return SearchMetrics{
                .isSolutionFound = true,
                .solutionCost = stepsCount,
                .numberOfStatesExplored = (int)minSteps.size(),
                .solutionPath = path};
        }
        if (minSteps.count(currentBitset) > 0 && minSteps[currentBitset] < stepsCount)
        {
            continue;
        }

        for (int i = 0; i < currentBitset.L; ++i)
        {
            cout << "Exploring bit index: " << i << endl;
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
                pq.push({newBitset, stepsCount + 1});
            }
        }
    }

    return SearchMetrics{
        .isSolutionFound = false,
        .solutionCost = -1,
        .numberOfStatesExplored = (int)minSteps.size(),
        .solutionPath = {}};
}

int main()
{
    BitsetTest::runTests();

    // // 128 bit input
    // string initialSequence = "00100000100000001011001110010010111010101100001000111101101000011101000111001011101001111001000001011110011011010100100100110011";
    // string targetSequence = "00000100010110011111000010000000001001100101100011111000110000101011001000000111010010111111001000100100000001000011101011011100";

    // 6 bit input
    // string initialSequence = "000000";
    // string targetSequence = "010101";

    // 1028 bit input
    string initialSequence = "00100000100000001011001110010010111010101100001000111101101000011101000111001011101001111001000001011110011011010100100100110011000001000101100111110000100000000010011001011000111110001100001010110010000001110100101111110010001001000000010000111010110111001000101001101101001000110101110011001010110000010100110100011000010011010010100111000011101111001010011110101010011011011111100110110110111110100110010000001011011100001001000101111101110110110101110000100011111001101101111010111011101001001010011101111111010010000000000100111000100111000010011101011011101011111100110111011010111110000110111001010111111111110001000011100101010010010100111110011001100001000101111110000100000001111001110010100010000111011111100111000010011101101111100111110101110101100111001011100001010001001111110101000111101110111111100101011110100101010010011110111100010010010100101111001000010100111101100111111101100111101100110100100011010011100011011110100011010101111100101001110000110000111101011101011010110110010000100000001001001000001010";
    string targetSequence = "01001001110100110011101100100011111100011011111011111010000101001011101110001001101010100111100010000011110111000000111111100110111001000100111001100101010101011111010101101001101110100001100001000001111101011110101110011001101011001010000110111111010101110100111001110011011001100000100101000010110111001101111110001011001001101001101011010100101000110110001001010100011001000110101001001101110101001001101100010100001111100110110111111011110101011001111101110111001100010000111001111001111000011011101100001010110110010000010111000111110010111000100010010110101010000100001010111101110001111010111101010101100001110011001111100110010011110010111101001101110001111001000011100110111111011011011001010000001110101100011110111110011011011111101110101011110011000000000111000011101110000010011010010111101100101100110011101000110011011110110001101101100010111100011000000110010101011011011000011000101100111111001001000011110011010001000000100011000010110100111001101111101101001010110101010110001100001011000010010111111111101101";

    // SearchMetrics bfsMetrics = bfs(initialSequence, targetSequence);
    // cout << "BFS Metrics:" << endl;
    // bfsMetrics.print();

    // cout << endl;

    printf("Generated hash unique seeds: \n");
    XorHash xorHash(initialSequence.size());

    printf("finished: \n");

    SearchMetrics greedySearchMetrics = greedySearch(initialSequence, targetSequence);
    cout << "Greedy Metrics:" << endl;
    greedySearchMetrics.print();
}
