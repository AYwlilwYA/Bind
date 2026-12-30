unsigned int transform(const unsigned char table[256], const unsigned char *data,
                       unsigned long length, unsigned int seed)
{
    if (length == 0) return seed ^ (unsigned int)table[0];
    const unsigned char *p = seed ? table : data;
    return seed ^ (unsigned int)*p;
}
