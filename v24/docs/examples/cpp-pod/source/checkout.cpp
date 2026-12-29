#include "pricing.hpp"
namespace parcel {
long checkout(long cents, long units) {
    const Price p = Price{cents};
    const Quantity q = Quantity{units};
    return subtotal(p, q);
}
}
