#include "scalars.h"
int64_t own_select_value(int64_t when_true, _Bool choose, int64_t when_false) {
    return choose ? when_true : when_false;
}
_Bool own_signed_lt(int64_t left, int64_t right) { return left < right; }
