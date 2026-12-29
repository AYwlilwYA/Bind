import { add } from "./bind_i64.mjs";
import { stock } from "./catalog.mjs";
import { subtotal, settlement, snapshot } from "./ledger.mjs";
export function report(kind: bigint, mode: bigint, units: bigint, rate: bigint, limit: bigint, active: boolean): bigint {
    if (kind === 0n) { return subtotal(stock(mode, units, rate, active),limit,active); }
    if (kind === 1n) { return settlement(mode,units,rate,active); }
    const a: readonly { readonly units: bigint; readonly active: boolean; }[] = stock(mode,units,rate,active);
    const b: readonly { readonly units: bigint; readonly active: boolean; }[] = stock(1n,0n,rate,false);
    return snapshot(a,b);
}
