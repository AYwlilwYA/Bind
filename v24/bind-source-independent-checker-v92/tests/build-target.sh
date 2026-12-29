#!/bin/sh
set -eu
bind="$1"; src="$2"; dest="$3"
"$bind" compile-target --target c-abi-native-source --standard bind-0.1 --source "$src" --cabi-export 'bind_report=Biz.Report@1::report' --cabi-export 'bind_quote=Biz.Price@1::quote' --cabi-export 'bind_eligible=Biz.Policy@1::eligible' --cabi-export 'bind_triangle=Biz.Math@1::triangle' --cabi-export 'bind_risk=Biz.Policy@1::risk' --cabi-export 'bind_check_divide=Biz.Policy@1::check_div_if' --output "$dest/libsettlement.so"
