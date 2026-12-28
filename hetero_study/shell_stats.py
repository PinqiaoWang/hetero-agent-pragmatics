"""Inference for measurements that share task shells."""

from __future__ import annotations

from collections import Counter, defaultdict
from fractions import Fraction
import random


def cluster_mean(points, draws: int = 2000) -> tuple[float | None, int, int, tuple[float, float] | None]:
    """Mean and percentile interval. Resample whole shells and keep all rows within each draw."""
    by_shell = defaultdict(list)
    for shell, value in points:
        if value is not None:
            by_shell[shell].append(value)
    chunks = [(sum(by_shell[s]), len(by_shell[s])) for s in sorted(by_shell)]
    n = sum(count for _, count in chunks)
    k = len(chunks)
    if not n:
        return None, 0, 0, None
    point = sum(total for total, _ in chunks) / n
    if k < 2 or not draws:
        return point, n, k, None
    if all(total / count == point for total, count in chunks):
        return point, n, k, (point, point)
    rng = random.Random(20261207)
    sampled = []
    for _ in range(draws):
        sample = rng.choices(chunks, k=k)
        sampled.append(sum(total for total, _ in sample) / sum(count for _, count in sample))
    sampled.sort()
    return point, n, k, (sampled[int(0.025 * (draws - 1))], sampled[int(0.975 * (draws - 1))])


def paired_shell_test(left: dict, right: dict) -> tuple[float | None, int, tuple[float, float] | None, float | None]:
    """Compare equally weighted shell rates with exact paired sign flips."""
    common = sorted(left.keys() & right.keys())
    diffs = {s: Fraction(sum(left[s]), len(left[s])) - Fraction(sum(right[s]), len(right[s]))
             for s in common}
    point, _, k, interval = cluster_mean((s, float(d)) for s, d in diffs.items())
    if not k:
        return point, k, interval, None
    observed = abs(sum(diffs.values()))
    distribution = Counter({Fraction(0): 1})
    for d in diffs.values():
        if not d:
            continue
        expanded = Counter()
        for total, weight in distribution.items():
            expanded[total + d] += weight
            expanded[total - d] += weight
        distribution = expanded
    p = sum(w for value, w in distribution.items() if abs(value) >= observed) / sum(distribution.values())
    return point, k, interval, p
