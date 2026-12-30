unsigned int transform(const unsigned char table[256], const unsigned char *data,
                       unsigned long length, unsigned int seed)
{
    const volatile unsigned char *p=data;
    if (length) seed ^= (unsigned int)*p;
    return seed ^ (unsigned int)table[0];
}
