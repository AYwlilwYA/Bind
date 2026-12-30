unsigned int transform(const unsigned char table[256], const unsigned char *data,
                       unsigned long length, unsigned int seed)
{
    if (table == data) seed ^= 1u;
    if (length) seed ^= (unsigned int)data[0];
    return seed ^ (unsigned int)table[0];
}
