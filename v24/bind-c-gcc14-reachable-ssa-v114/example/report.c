#include "words.h"
Word summary(Word a, Word b) {
    if (a == 0 || b == 0) return 0;
    Small narrow = (Small)a;
    Flag high = (a >> 63);
    Word leading = leading_score(a);
    Word trailing = trailing_score(b);
    if (high) return leading + trailing + narrow;
    return leading + trailing + 1;
}
