#ifndef BIND_BYTE_OUTPUT_V1_H
#define BIND_BYTE_OUTPUT_V1_H
#include <stdint.h>
/* Explicit Linux AMD64 SysV bounded output ABI; actual symbol in manifest.
   Both spans <=1024, caller supplies valid live disjoint memory. Nonempty
   regions disjoint from output length/fuel. On failure output/length stay
   untouched. Input not copied; result copied once only after all checks. */
typedef uint32_t (*bind_byte_output_v1_fn)(
    uint8_t *out_data,uint64_t out_capacity,uint64_t *out_length,
    uint32_t *fuel,const uint8_t *input_data,uint64_t input_length);
enum bind_byte_output_v1_status {
 BIND_BYTES_VALUE=0,BIND_BYTES_OVERFLOW=1,BIND_BYTES_BUDGET=2,
 BIND_BYTES_BAD_ARGUMENT=3,BIND_BYTES_DIVIDE_ZERO=4,BIND_BYTES_BOUNDS=5
};
#endif
