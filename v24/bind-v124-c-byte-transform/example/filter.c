long strip_spaces(const unsigned char *input, long n, unsigned char *output) {
    long written = 0L;
    long i = 0L;
    while (i < n) {
        unsigned char b = input[i];
        if ((long)b != 32L) {
            output[written] = b;
            written = written + 1L;
        }
        i = i + 1L;
    }
    return written;
}
