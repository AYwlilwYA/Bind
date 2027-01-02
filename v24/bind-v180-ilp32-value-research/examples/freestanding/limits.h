/* Research fixture: only the compiler-supplied scalar facts this sample needs.
 * Not a libc replacement, and not a general C limits.h implementation. */
#ifndef RESEARCH_FIXTURE_LIMITS_H
#define RESEARCH_FIXTURE_LIMITS_H
#define CHAR_BIT __CHAR_BIT__
#define CHAR_MIN (-__SCHAR_MAX__ - 1)
#define CHAR_MAX __SCHAR_MAX__
#endif
