#pragma once
#include <cstdint>

namespace bind {
// The carrier and source type share one width universe. Validate before
// any narrowing or shift; 64-bit masks never shift by the word width.
inline constexpr bool valid_integer_width(int64_t bits) noexcept {
    return bits==8 || bits==16 || bits==32 || bits==64;
}
inline constexpr bool integer_carrier_bits_valid(uint64_t bits,uint8_t width) noexcept {
    return valid_integer_width(width) && (width==64 || (bits>>width)==0);
}
// For an already-validated integer width only.
inline constexpr uint64_t integer_bits_mask(uint8_t width) noexcept {
    return width==64 ? UINT64_MAX : ((uint64_t(1)<<width)-1);
}
} // namespace bind
