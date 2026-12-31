#ifndef OWN_SCALARS_H
#define OWN_SCALARS_H
#include <stdint.h>
int64_t own_select_value(int64_t when_true, _Bool choose, int64_t when_false);
_Bool own_signed_lt(int64_t left, int64_t right);
#endif
