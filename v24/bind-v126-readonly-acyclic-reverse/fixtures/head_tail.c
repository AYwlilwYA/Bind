/* Independently authored acyclic readonly span example, not Linux. */
unsigned int head_tail(const unsigned char table[256],
                       const unsigned char *data,
                       unsigned long length,
                       unsigned int seed)
{
    if (length == 0ul)
        return seed;
    unsigned int first = (unsigned int)data[0ul];
    unsigned int last = (unsigned int)data[length - 1ul];
    return seed + (unsigned int)table[(unsigned long)first]
                + (unsigned int)table[(unsigned long)last];
}
