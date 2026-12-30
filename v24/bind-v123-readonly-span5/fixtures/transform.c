/* Original self-authored readonly two-buffer transform. */
unsigned int transform(const unsigned char table[256],
                       const unsigned char *data,
                       unsigned long length, unsigned int seed)
{
    unsigned int acc = seed;
    for (unsigned long i = 0; i < length; ++i) {
        unsigned int x = (unsigned int)data[i];
        unsigned int k = (acc ^ x) & 255u;
        unsigned int y = (unsigned int)table[(unsigned long)k];
        acc = (acc * 33u) ^ y;
    }
    return acc;
}
