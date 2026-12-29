#include "pricing.hpp"
namespace parcel {
bool eligible(bool member) {
    return choose<bool>(member, true, false);
}
}
