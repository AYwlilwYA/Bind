from bind_checked_py import i64, bind_add
from catalog import observed, worth, score
def sales(values: list[i64], threshold: i64, factor: i64, denominator: i64, gate: i64) -> list[i64]:
    return [score(value, factor) for value in observed(values, gate) if value > threshold if worth(value, threshold, denominator)]
def flags(masks: list[bool], active: bool) -> list[bool]:
    return [not flag for flag in masks if flag or active]
def summarize(values: list[i64], item: i64) -> i64:
    # A comprehension item shadows the outer parameter, which survives.
    chosen: list[i64] = [bind_add(item, 2) for item in values]
    chosen = [item for item in chosen if item > 0]
    total: i64 = item
    for value in chosen:
        total = bind_add(total, value)
    return total
