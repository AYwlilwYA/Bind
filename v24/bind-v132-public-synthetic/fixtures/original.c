#include <zlib.h>
unsigned long frame_crc(unsigned long seed, const unsigned char *left, unsigned int left_len, const unsigned char *right, unsigned int right_len) {
    unsigned long acc = crc32(seed, left, left_len);
    return crc32(acc, right, right_len);
}
