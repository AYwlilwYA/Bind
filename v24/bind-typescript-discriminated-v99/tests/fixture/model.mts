export type Item = { readonly units: bigint; readonly active: boolean; };
export type Decision = { readonly kind: "sale"; readonly net: bigint; } | { readonly kind: "return"; readonly net: bigint; };
export function item(units: bigint, active: boolean): Item {
    return { units: units, active: active };
}
export function decision(amount: bigint, positive: boolean): Decision {
    if (positive) { return { kind: "sale", net: amount }; }
    return { kind: "return", net: amount };
}
