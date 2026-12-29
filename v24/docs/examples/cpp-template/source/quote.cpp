#include "pricing.hpp"
namespace parcel {
long quote(long cents, bool member) {
    const bool apply = eligible(member);
    const Price price = Price{cents};
    const long discount = price.cents - 10L;
    return choose<long>(apply, discount, price.cents);
}
}
