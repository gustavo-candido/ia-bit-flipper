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
     * @brief Construct a Bitset with a specified size.
     *
     * @param size The size of the Bitset.
     */
    Bitset(int size) : bits(size) {}

    /**
     * @brief Construct a Bitset from a string of '0' and '1' characters.
     *
     * @param s The string representing the Bitset.
     */
    Bitset(string s) : bits(s.size())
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
     * @brief Check if an index is within the boundaries of the Bitset.
     *
     * @param index The index to check.
     */
    bool isOnBitsetBoundaries(int index)
    {
        return (index >= 0 && index < bits.size());
    }

    /**
     * @brief Set a bit at a specific index to true.
     *
     * @param index The index of the bit to set.
     */
    void set(int index)
    {
        try
        {
            if (!isOnBitsetBoundaries(index))
            {
                throw out_of_range(format("Bitset::Error::set: Index {} out of bounds", index));
                return;
            }
        }
        catch (const exception &e)
        {
            cerr << e.what() << endl;
        }

        bits[index] = true;
    }

    /**
     * @brief Set bits in a range [begin, end) to true.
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
                return;
            }

            if (!isOnBitsetBoundaries(begin) || !isOnBitsetBoundaries(end - 1))
            {
                throw out_of_range(format("Bitset::Error::set:(begin,end): Range indices out of bounds (begin: {}, end: {})", begin, end));
                return;
            }
        }
        catch (const exception &e)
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
            if (!isOnBitsetBoundaries(index))
            {
                throw out_of_range(format("Bitset::Error::reset: Index {} out of bounds", index));
                return;
            }
        }
        catch (const exception &e)
        {
            cerr << e.what() << endl;
        }

        bits[index] = false;
    }

    /**
     * @brief Reset bits in a range [begin, end) to false.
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
                return;
            }

            if (!isOnBitsetBoundaries(begin) || !isOnBitsetBoundaries(end - 1))
            {
                throw out_of_range("Index out of bounds");
                return;
            }
        }
        catch (const exception &e)
        {
            cerr << e.what() << endl;
        }

        for (int i = begin; i < end; ++i)
        {
            bits[i] = false;
        }
    }

    /**
     * @brief Flip a bit at a specific index (true becomes false, false becomes true).
     *
     * @param index The index of the bit to flip.
     */
    void flip(int index)
    {
        try
        {
            if (!isOnBitsetBoundaries(index))
            {
                throw out_of_range(format("Bitset::Error::flip: Index {} out of bounds", index));
                return;
            }
        }
        catch (const exception &e)
        {
            cerr << e.what() << endl;
        }

        bits[index] = !bits[index];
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
        end = min(static_cast<int>(bits.size()), end);

        for (int i = begin; i < end; ++i)
        {
            bits[i] = !bits[i];
        }
    }
};

class BitsetTest
{
public:
    static void runTests()
    {
        testBoundaries();
        cout << "✅ Boundaries tests passed." << endl;
        testEquality();
        cout << "✅ Equality tests passed" << endl;
        testSet();
        cout << "✅ Set tests passed." << endl;
        testReset();
        cout << "✅ Reset tests passed." << endl;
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

    static void testBoundaries()
    {
        Bitset b("00000");
        assert(b.isOnBitsetBoundaries(0));
        assert(b.isOnBitsetBoundaries(4));
        assert(!b.isOnBitsetBoundaries(-1));
        assert(!b.isOnBitsetBoundaries(5));
    }

    static void testSet()
    {
        Bitset b("00000");
        b.set(1);
        assert(b == Bitset("01000"));
        b.set(0, 3);
        assert(b == Bitset("11100"));
    }

    static void testReset()
    {
        Bitset b("11111");
        b.reset(2);
        assert(b == Bitset("11011"));
        b.reset(1, 4);
        assert(b == Bitset("10001"));
    }

    static void testFlip()
    {
        Bitset b("000000");
        b.flip(1);
        b.flip(3);
        b.flip(5);
        assert(b == Bitset("010101"));
        b.flipRangeClamp(0, 6);
        assert(b == Bitset("101010"));
        b.flipRangeClamp(-1, 7); 
        assert(b == Bitset("010101"));
    }
};

int main()
{
    BitsetTest::runTests();
}