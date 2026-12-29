import { add, sub, mul, div } from "./bind_i64.mjs";
import { stock, decisions, flags } from "./catalog.mjs";
import type { Item, Decision } from "./model.mjs";
export function settle(d: Decision): bigint {
    switch (d.kind) {
        case "sale": { return d.net; }
        case "return": { return sub(0n, d.net); }
    }
}
export function subtotal(rows: readonly Item[], limit: bigint, active: boolean): bigint {
    let total: bigint = 0n;
    for (const row of rows) {
        if (row.active && row.units < limit) {
            for (const flag of flags(active)) {
                if (flag) { total = add(total, row.units); }
            }
        } else { total = add(total, 1n); }
    }
    const _bindFor1: bigint = 0n;
    return add(total, _bindFor1);
}
export function settlement(mode: bigint, units: bigint, rate: bigint, active: boolean): bigint {
    let total: bigint = 0n;
    for (const d of decisions(mode,units,rate,active)) {
        total = add(mul(total, 10n), settle(d));
    }
    return total;
}
export function snapshot(rows: readonly Item[], replacement: readonly Item[]): bigint {
    let current: readonly Item[] = rows;
    let total: bigint = 0n;
    for (const row of current) {
        current = replacement;
        total = add(total, row.units);
    }
    return total;
}
