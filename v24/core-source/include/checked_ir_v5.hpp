#pragma once
#include "ir.hpp"
namespace bind {
// Source-independent wire modules. No layout change to Program or Value.
Json describe_checked_ir_v5(const Program&);
Program load_checked_ir_v5(const Json&);
}
