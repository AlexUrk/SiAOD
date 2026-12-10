#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР №6. Сравнение линейного, бинарного и интерполяционного поиска."""
from __future__ import annotations

import argparse
import bisect
import csv
import random
import statistics
import time
from pathlib import Path


def linear_search(a: list[int], key: int) -> tuple[int, int]:
    comparisons = 0
    for i, value in enumerate(a):
        comparisons += 1
        if value == key:
            return i, comparisons
    return -1, comparisons


def binary_search(a: list[int], key: int) -> tuple[int, int]:
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        comparisons += 1
        if a[mid] == key:
            return mid, comparisons
        comparisons += 1
        if a[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comparisons


def interpolation_search(a: list[int], key: int) -> tuple[int, int]:
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        comparisons += 1
        if key < a[lo]:
            return -1, comparisons
        comparisons += 1
        if key > a[hi]:
            return -1, comparisons
        if a[lo] == a[hi]:
            comparisons += 1
            return (lo, comparisons) if a[lo] == key else (-1, comparisons)
        mid = lo + (key - a[lo]) * (hi - lo) // (a[hi] - a[lo])
        comparisons += 1
        if a[mid] == key:
            return mid, comparisons
        comparisons += 1
        if a[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comparisons


def make_dataset(n: int, distribution: str, rng: random.Random) -> list[int]:
    if distribution == "uniform":
        return sorted(rng.randint(0, 10 * n) for _ in range(n))
    if distribution == "exponential":
        return sorted(int(rng.expovariate(1.0 / 1000.0)) for _ in range(n))
    raise ValueError(f"Неизвестное распределение: {distribution!r}")


def pick_keys(a: list[int], rng: random.Random, count: int,
              present: bool) -> list[int]:
    if present:
        return [a[rng.randrange(len(a))] for _ in range(count)]
    have = set(a)
    hi = (a[-1] if a else 0) + 2
    keys = []
    while len(keys) < count:
        k = rng.randint(-hi, hi)
        if k not in have:
            keys.append(k)
    return keys


ALGORITHMS = [
    ("linear", linear_search),
    ("binary", binary_search),
    ("interpolation", interpolation_search),
]
SIZES = [1_000, 3_000, 10_000, 30_000, 100_000]
FAST_SIZES = [1_000, 2_000, 4_000, 8_000, 16_000]
REPEATS = 5
N_KEYS = 200


def verify_one(a: list[int], key: int) -> None:
    j = bisect.bisect_left(a, key)
    present = j < len(a) and a[j] == key
    assert present == (key in a)
    for name, fn in ALGORITHMS:
        result, comparisons = fn(a, key)
        assert isinstance(comparisons, int) and comparisons >= 0, (name, a, key)
        if present:
            assert 0 <= result < len(a) and a[result] == key, (name, a, key)
            if name == "linear":
                assert result == a.index(key), (name, a, key)
        else:
            assert result == -1, (name, a, key, result)
        if not a:
            assert comparisons == 0, name


def self_check() -> None:
    cases = [
        ([], 1), ([7], 7), ([7], 3), ([1, 3, 3, 5, 8, 13, 21], 1),
        ([1, 3, 3, 5, 8, 13, 21], 21),
        ([1, 3, 3, 5, 8, 13, 21], 4),
        ([1, 3, 3, 5, 8, 13, 21], 100),
        ([5, 5, 5, 5], 5), ([5, 5, 5, 5], 4),
        ([-12, -9, -9, -2, 0, 4], -9),
        ([-12, -9, -9, -2, 0, 4], -10),
        ([0, 0, 0, 1, 1, 100_000], 100_000),
    ]
    for a, key in cases:
        verify_one(a, key)
    rng = random.Random(0)
    for _ in range(300):
        n = rng.randint(0, 80)
        a = sorted(rng.randint(-100, 100) for _ in range(n))
        for key in (rng.randint(-110, 110), a[rng.randrange(n)] if n else 0):
            verify_one(a, key)
    for distribution in ("uniform", "exponential"):
        for n in (1, 20, 200):
            a = make_dataset(n, distribution, rng)
            for key in pick_keys(a, rng, 20, True) + pick_keys(a, rng, 20, False):
                verify_one(a, key)
    print("self_check: OK (граничные случаи, 300 случайных массивов, оба распределения)")


def bench(fn, a: list[int], keys: list[int]) -> float:
    for k in keys:
        fn(a, k)
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        for k in keys:
            fn(a, k)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def mean_comparisons(fn, a: list[int], keys: list[int]) -> float:
    return statistics.mean(fn(a, k)[1] for k in keys)


def write_graphs(rows: list[dict], output: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.5), layout="constrained")
    for col, distribution in enumerate(("uniform", "exponential")):
        for name, _ in ALGORITHMS:
            for present in ("present", "absent"):
                entries = sorted((r for r in rows if r["distribution"] == distribution
                                  and r["algorithm"] == name and r["key_status"] == present),
                                 key=lambda r: r["n"])
                ns = [r["n"] for r in entries]
                style = "-" if present == "present" else "--"
                label = f"{name} / {present}"
                axes[0, col].plot(ns, [r["mean_comparisons"] for r in entries],
                                  linestyle=style, marker="o", markersize=3, label=label)
                axes[1, col].plot(ns, [r["microseconds_per_query"] for r in entries],
                                  linestyle=style, marker="o", markersize=3, label=label)
        axes[0, col].set_title(f"{distribution}: comparisons")
        axes[1, col].set_title(f"{distribution}: time per search")
        for row_idx in (0, 1):
            ax = axes[row_idx, col]
            ax.set_xscale("log", base=2)
            ax.set_yscale("log")
            ax.set_xlabel("n")
            ax.grid(True, which="both", alpha=0.25)
        axes[0, col].set_ylabel("Mean key comparisons")
        axes[1, col].set_ylabel("Microseconds per query")
    axes[0, 0].legend(loc="upper left", fontsize=8)
    axes[0, 1].legend(loc="upper left", fontsize=8)
    fig.suptitle("Lab 06: search algorithms | variant 2, seed 32")
    fig.savefig(output, dpi=160)
    plt.close(fig)


def run_benchmarks(seed: int, sizes: list[int], output: Path) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    print("distribution          n   status    algorithm      comparisons   time, s")
    for distribution in ("uniform", "exponential"):
        for n in sizes:
            a = make_dataset(n, distribution, rng)
            for present in (True, False):
                keys = pick_keys(a, rng, N_KEYS, present)
                for name, fn in ALGORITHMS:
                    comparisons = mean_comparisons(fn, a, keys)
                    duration = bench(fn, a, keys)
                    rows.append({
                        "variant": 2, "seed": seed, "distribution": distribution,
                        "n": n, "key_status": "present" if present else "absent",
                        "algorithm": name, "mean_comparisons": round(comparisons, 4),
                        "median_time_s": round(duration, 8),
                        "microseconds_per_query": round(duration * 1_000_000 / len(keys), 4),
                        "queries": len(keys), "repeats": REPEATS,
                    })
                    print(f"{distribution:<13} {n:>8}   {rows[-1]['key_status']:<7} "
                          f"{name:<14} {comparisons:>10.2f} {duration:>10.6f}")
    path = output / "lab06-results-variant2.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_graphs(rows, output / "lab06-graphs-variant2.png")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", type=int, required=True)
    parser.add_argument("--fast", action="store_true", help="Пять размеров до 16000")
    args = parser.parse_args()
    if args.variant != 2:
        raise SystemExit("Этот комплект подготовлен для варианта №2")
    random.seed(30 + args.variant)
    self_check()
    output = Path(__file__).resolve().parent
    run_benchmarks(30 + args.variant, FAST_SIZES if args.fast else SIZES, output)


if __name__ == "__main__":
    main()
