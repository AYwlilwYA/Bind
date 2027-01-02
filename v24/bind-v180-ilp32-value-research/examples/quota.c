#include <stdint.h>
#include <stdbool.h>
#include <limits.h>
/* Original synthetic scalar quota / block-accounting functions.
 * No kernel internals, external memory, pointers, assembly or host effect. */
unsigned long page_count(unsigned long bytes, unsigned long unit)
{
    unsigned long whole;
    if (unit == 0UL) { return 0UL; }
    whole = bytes / unit;
    if (bytes % unit != 0UL) { whole = whole + 1UL; }
    return whole;
}
unsigned long take_quota(unsigned long available, unsigned long requested)
{
    if (requested > available) { return 0UL; }
    return available - requested;
}
unsigned long classify_budget(unsigned long total, unsigned long reserve)
{
    if (total < reserve) { return 0UL; }
    return (total - reserve) / 8UL;
}
unsigned long next_sequence(unsigned long sequence)
{
    return sequence + 1UL;
}
unsigned long mask_flags(unsigned long flags, unsigned long allow)
{
    return flags & allow;
}
unsigned long merge_flags(unsigned long old_flags, unsigned long new_flags)
{
    return old_flags | new_flags;
}
int signed_credit(long amount, unsigned int threshold)
{
    return amount < threshold;
}
unsigned long reserve_blocks(unsigned long available, unsigned long bytes,
                              unsigned long unit, unsigned long reserve)
{
    unsigned long needed;
    needed = page_count(bytes, unit);
    if (unit == 0UL) { return 0UL; }
    if (needed > available) { return 0UL; }
    return classify_budget(take_quota(available, needed), reserve);
}

unsigned int shift_mask(unsigned int value, unsigned int count) { return value << count; }
int signed_add(int a, int b) { return a + b; }
int signed_div(int a, int b) { return a / b; }
int signed_right(int a, unsigned int count) { return a >> count; }
int narrow_unsigned(unsigned int value) { return (int)value; }
