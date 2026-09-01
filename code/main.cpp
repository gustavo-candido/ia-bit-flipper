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
     * @brief Check if an index is within the boundaries of the bitset.
     *
     * @param index The index to check.
     */
    bool isOnBitsetBoundaries(int index)
    {
        return (index > 0 && index < bits.size());
    }

    /**
     * @brief Set a bit at a specific index to true.
     *
     * @param index The index of the bit to set.
     */
    void set(int index)
    {
        if (!isOnBitsetBoundaries(index))
        {
            throw out_of_range(format("Bitset::Error::set: Index {} out of bounds", index));
            return;
        }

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
        try
        {
            if (end < begin)
            {
                throw invalid_argument(format("Bitset::Error::set(begin,end): End index ({}) cannot be less than begin index ({})", end, begin));
            }

            if (!isOnBitsetBoundaries(begin) || !isOnBitsetBoundaries(end - 1))
            {
                throw out_of_range(format("Bitset::Error::set:(begin,end): Range indices out of bounds (begin: {}, end: {})", begin, end));
            }
        }
        catch (const out_of_range &e)
        {
            cerr << e.what() << endl;
        }
        catch (const invalid_argument &e)
        {
            cerr << e.what() << endl;
        }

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
        try
        {
            if (isOnBitsetBoundaries(index))
            {
                bits[index] = false;
            }
        }
        catch (const out_of_range &e)
        {
            cerr << e.what() << endl;
        }
    }

    /**
     * @brief Reset bits in a range to false.
     *
     * @param begin The starting index of the range.
     * @param end The ending index of the range.
     */
    void reset(int begin, int end)
    {
        try
        {
            if (end < begin)
            {
                throw invalid_argument("End index cannot be less than begin index");
            }

            if (isOnBitsetBoundaries(begin) || isOnBitsetBoundaries(end - 1))
            {
                throw out_of_range("Index out of bounds");
            }

            for (int i = begin; i < end; ++i)
            {
                bits[i] = false;
            }
        }
        catch (const out_of_range &e)
        {
            cerr << e.what() << endl;
        }
        catch (const invalid_argument &e)
        {
            cerr << e.what() << endl;
        }
    }
};

int main()
{
    Bitset b1("1101");

    try
    {
        b1.set(-1); // This will throw an exception
    }
    catch (const out_of_range &e)
    {
        cerr << e.what() << endl; // Handle the exception
    }
}