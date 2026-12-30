#pragma once
#include <string>
#include <string_view>

namespace bind {
struct Json;
// Identity encodes the already-admitted Json value, not its original bytes.
// Deliberately distinct from dump(), which is observable via json_text().
enum class IdentityProfile {PublicV1, LegacyCppV0};
inline constexpr std::string_view identity_profile_name(IdentityProfile profile) {
    return profile==IdentityProfile::PublicV1 ? "bind-canonical-json-v1" :
        "bind-legacy-cpp-json-v0";
}
std::string identity_dump(const Json&, IdentityProfile = IdentityProfile::PublicV1);
} // namespace bind
