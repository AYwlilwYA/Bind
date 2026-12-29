import { mul } from "./bind_i64.mjs";
import { item, decision } from "./model.mjs";
import type { Item, Decision } from "./model.mjs";
export function stock(mode: bigint, units: bigint, rate: bigint, active: boolean): readonly Item[] {
    if (mode === 0n) { return []; }
    if (mode === 1n) { return [item(mul(units, rate), active)]; }
    return [item(mul(units, rate), active), item(units, true), item(rate, false)];
}
export function decisions(mode: bigint, units: bigint, rate: bigint, active: boolean): readonly Decision[] {
    if (mode === 0n) { return []; }
    if (mode === 1n) { return [decision(mul(units, rate), active)]; }
    return [decision(mul(units, rate), active), decision(units, true), decision(rate, false)];
}
export function flags(active: boolean): readonly boolean[] {
    return [active, true];
}
