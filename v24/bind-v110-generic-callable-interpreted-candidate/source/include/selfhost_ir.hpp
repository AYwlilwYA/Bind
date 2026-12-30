#pragma once
#include "ir.hpp"

namespace bind {
// Independent strict decoder/verifier for describe(Program) schema 1.
// Does not accept source graphs, call lower(), or infer missing fields.
// Initial milestone admits only a proven non-effectful IR subset. A loaded
// program can be executed through the same native VM or supplied to the
// normal native code generator (the latter performs its own validation).
Program load_selfhost_ir(const Json&);
} // namespace bind
