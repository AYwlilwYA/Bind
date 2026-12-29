#include "pricing.hpp"
namespace parcel {
long subtotal(Price price, Quantity quantity) {
    return price.cents * quantity.units;
}
}
