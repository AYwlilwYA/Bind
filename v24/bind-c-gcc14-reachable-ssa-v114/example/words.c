#include "words.h"
Word leading_score(Word v) {
    /* The intrinsic has an explicitly nonzero domain. */
    return (Word)__builtin_clzll(v);
}
Word trailing_score(Word v) {
    return (Word)__builtin_ctzll(v);
}
/* Unrelated API: not part of the selected scalar closure, must not execute. */
Word pointer_api(Word *v) { return *v; }
