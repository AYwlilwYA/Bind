// Explicit immutable checked collection transport; ordinary TS implementation.
export function len<T>(a: readonly T[]): bigint { return BigInt(a.length); }
export function at<T>(a: readonly T[], i: bigint): T {
  if (i < 0n || i >= BigInt(a.length)) throw new Error("E_BOUNDS");
  return a[Number(i)];
}
export function append<T>(a: readonly T[], value: T): readonly T[] {
  return [...a, value];
}
