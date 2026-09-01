#include <bits/stdc++.h>
using namespace std;

struct Bitset
{
    /**
     * @brief A simple implementation of a bitset using a vector of bools.
     *
     * @param size The size of the bitset.
     */
    vector<bool> bits;

    /**
     * @brief Construct a bitset with a specified size.
     *
     * @param size The size of the bitset.
     */
    Bitset(int size) : bits(size) {}

    /**
     * @brief Construct a bitset from a string of '0' and '1' characters.
     *
     * @param s The string representing the bitset.
     */
    Bitset(string s) : bits(s.size())
    {
        for (int i = 0; i < s.size(); ++i)
        {
            bits[i] = (s[i] == '1');
        }
    }

    /**
     * @brief Check if two bitsets are equal.
     *
     * @param other The other bitset to compare with.
     * @return true if the bitsets are equal, false otherwise.
     */
    bool operator==(const Bitset &other) const
    {
        return bits == other.bits;
    }

    /**
     * @brief Set a bit at a specific index to true.
     *
     * @param index The index of the bit to set.
     */
    void set(int index)
    {
        bits[index] = true;
    }

    /**
     * @brief Set bits in a range to true.
     *
     * @param begin The starting index of the range.
     * @param end The ending index of the range.
     */
    void set(int begin, int end)
    {
        for (int i = begin; i < end; ++i)
        {
            bits[i] = true;
        }
    }

    /**
     * @brief Reset a bit at a specific index to false.
     *
     * @param index The index of the bit to reset.
     */
    void reset(int index)
    {
        bits[index] = false;
    }

    /**
     * @brief Reset bits in a range to false.
     *
     * @param begin The starting index of the range.
     * @param end The ending index of the range.
     */
    void reset(int begin, int end)
    {
        for (int i = begin; i < end; ++i)
        {
            bits[i] = false;
        }
    }
}; 

int main()
{
    Bitset b1("1101");
    int n;
    cin >> n;
    cout << b1.bits.size() << "\n";
}