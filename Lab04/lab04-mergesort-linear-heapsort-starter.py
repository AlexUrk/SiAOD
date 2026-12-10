 #!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import csv
import platform
import random
import statistics
import time
from pathlib import Path


def merge(left: list, right: list, key) -> list:
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def merge_sort(a: list, key=lambda x: x) -> list:
    if len(a) < 2:
        return list(a)
    middle = len(a) // 2
    return merge(merge_sort(a[:middle], key), merge_sort(a[middle:], key), key)


def counting_pass(a: list, key, key_max: int) -> list:
    if key_max < 0:
        raise ValueError("key_max должен быть неотрицательным")
    counts = [0] * (key_max + 1)
    for item in a:
        index = key(item)
        if not isinstance(index, int) or not 0 <= index <= key_max:
            raise ValueError("ключ вне диапазона [0, key_max]")
        counts[index] += 1
    for i in range(1, len(counts)):
        counts[i] += counts[i - 1]
    result = [None] * len(a)
    for item in reversed(a):
        index = key(item)
        counts[index] -= 1
        result[counts[index]] = item
    return result


def counting_sort(a: list[int], key_max: int) -> list[int]:
    return counting_pass(a, lambda x: x, key_max)


def radix_sort_lsd(a: list[int]) -> list[int]:
    if any(not isinstance(x, int) or x < 0 for x in a):
        raise ValueError("RadixSort принимает неотрицательные целые числа")
    result = list(a)
    maximum = max(result, default=0)
    exp = 1
    while maximum // exp:
        result = counting_pass(result, lambda x: (x // exp) % 10, 9)
        exp *= 10
    return result


def sift_down(a: list[int], i: int, n: int) -> None:
    while 2 * i + 1 < n:
        child = 2 * i + 1
        if child + 1 < n and a[child + 1] > a[child]:
            child += 1
        if a[i] >= a[child]:
            break
        a[i], a[child] = a[child], a[i]
        i = child


def heap_sort(a: list[int]) -> None:
    n = len(a)
    for i in range(n // 2 - 1, -1, -1):
        sift_down(a, i, n)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        sift_down(a, 0, end)


def quick_sort(a: list[int], rng: random.Random | None = None) -> list[int]:
    if rng is None:
        rng = random
    result = list(a)
    stack = [(0, len(result))]
    while stack:
        lo, hi = stack.pop()
        if hi - lo < 2:
            continue
        pivot = result[rng.randrange(lo, hi)]
        lt, i, gt = lo, lo, hi
        while i < gt:
            if result[i] < pivot:
                result[lt], result[i] = result[i], result[lt]
                lt += 1
                i += 1
            elif result[i] > pivot:
                gt -= 1
                result[i], result[gt] = result[gt], result[i]
            else:
                i += 1
        parts = [(lo, lt), (gt, hi)]
        parts.sort(key=lambda p: p[1] - p[0], reverse=True)
        stack.extend((left, right) for left, right in parts if right - left > 1)
    return result


def heap_sorted(a: list[int]) -> list[int]:
    result = list(a)
    heap_sort(result)
    return result


SORTS = {
    "merge_sort": merge_sort,
    "counting_sort": lambda a: counting_sort(a, key_max=999),
    "radix_sort_lsd": radix_sort_lsd,
    "heap_sort": heap_sorted,
    "quick_sort": lambda a: quick_sort(a, random.Random(0)),
}


def is_max_heap(a: list[int]) -> bool:
    return all(a[(i - 1) // 2] >= a[i] for i in range(1, len(a)))


def self_check() -> None:
    boundary = [[], [7], [0], [5, 5, 5], [1, 2, 3, 4, 5], [5, 4, 3, 2, 1]]
    rng = random.Random(0)
    samples = boundary + [
        [rng.randint(0, 999) for _ in range(rng.randint(0, 60))]
        for _ in range(200)
    ]
    for name, fn in SORTS.items():
        for data in samples:
            original = list(data)
            result = fn(data)
            assert data == original, f"{name}: изменён исходный массив"
            assert result == sorted(data), f"{name}: неверная сортировка на {data}"
        print(f"  {name}: OK")

    pairs = [(2, "a"), (1, "b"), (2, "c"), (1, "d")]
    expected_pairs = sorted(pairs, key=lambda p: p[0])
    assert merge_sort(pairs, key=lambda p: p[0]) == expected_pairs
    assert counting_pass(pairs, lambda p: p[0], 2) == expected_pairs
    digits = [(21, "a"), (11, "b"), (12, "c"), (22, "d"), (31, "e")]
    assert counting_pass(digits, lambda p: p[0] % 10, 9) == sorted(
        digits, key=lambda p: p[0] % 10
    )

    heap = [5, 1, 9, 3, 7, 0, 2, 8, 6, 4]
    for i in range(len(heap) // 2 - 1, -1, -1):
        sift_down(heap, i, len(heap))
    assert is_max_heap(heap)
    assert heap[0] == 9

    values = [4, 1, 4, 2, 0]
    assert heap_sort(values) is None
    assert values == [0, 1, 2, 4, 4]
    assert radix_sort_lsd([170, 45, 75, 90, 802, 24, 2, 66]) == [
        2, 24, 45, 66, 75, 90, 170, 802
    ]
    print("  стабильность MergeSort/CountingSort/разрядного прохода: OK")
    print("  свойство кучи и сортировка на месте: OK")
    print("self_check: OK")


SIZES = [1_000, 3_000, 10_000, 30_000, 100_000]
FAST_SIZES = [1_000, 2_000, 4_000, 8_000, 16_000]
REPEATS = 5
SMALL_KEY_MAX = 100
WIDE_KEY_MAX = 10**9


def make_datasets(rng: random.Random, n: int) -> dict[str, list[int]]:
    almost = list(range(n))
    for _ in range(max(1, n // 100)):
        i, j = rng.randrange(n), rng.randrange(n)
        almost[i], almost[j] = almost[j], almost[i]
    return {
        "random_wide": [rng.randint(0, WIDE_KEY_MAX) for _ in range(n)],
        "random_small": [rng.randint(0, SMALL_KEY_MAX) for _ in range(n)],
        "sorted": list(range(n)),
        "reversed": list(range(n, 0, -1)),
        "almost_sorted": almost,
    }


def bench(fn, data: list[int]) -> float:
    fn(list(data))
    times = []
    for _ in range(REPEATS):
        arg = list(data)
        start = time.perf_counter()
        fn(arg)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def run_benchmarks(seed: int, sizes: list[int] | None = None, output_dir: Path | None = None) -> list[dict]:
    if sizes is None:
        sizes = SIZES
    if output_dir is None:
        output_dir = Path(__file__).resolve().parent
    algorithms = [
        ("merge_sort", merge_sort),
        ("counting_sort", lambda a: counting_sort(a, max(a, default=0))),
        ("radix_sort_lsd", radix_sort_lsd),
        ("heap_sort", heap_sort),
        ("quick_sort", quick_sort),
        ("sorted", sorted),
    ]
    rng = random.Random(seed)
    records = []
    for n in sizes:
        datasets = make_datasets(rng, n)
        print(f"n = {n}:", flush=True)
        for distribution, data in datasets.items():
            for name, fn in algorithms:
                if name == "counting_sort" and distribution == "random_wide":
                    print(f"  {distribution:<14} {name:<16} SKIP (диапазон ключей)")
                    records.append({"n": n, "distribution": distribution,
                                    "algorithm": name, "median_s": "",
                                    "status": "skipped_key_range"})
                    continue
                elapsed = bench(fn, data)
                print(f"  {distribution:<14} {name:<16} {elapsed:.6f} c", flush=True)
                records.append({"n": n, "distribution": distribution,
                                "algorithm": name, "median_s": f"{elapsed:.9f}",
                                "status": "ok"})
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = output_dir / f"lab04-results-variant{seed - 30}.csv"
    with filename.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["n", "distribution", "algorithm", "median_s", "status"])
        writer.writeheader()
        writer.writerows(records)
    print(f"Таблица: {filename}")
    try:
        plot_results(records, seed - 30, output_dir)
    except ImportError:
        print("matplotlib не установлен: CSV сохранён, график не построен")
    return records


def plot_results(records: list[dict], variant: int, output_dir: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    distributions = ["random_wide", "random_small", "sorted", "reversed", "almost_sorted"]
    names = ["merge_sort", "counting_sort", "radix_sort_lsd", "heap_sort", "quick_sort", "sorted"]
    fig, axes = plt.subplots(2, 3, figsize=(16, 9.5))
    for ax, distribution in zip(axes.flat, distributions):
        for name in names:
            data = sorted(
                (int(row["n"]), float(row["median_s"]))
                for row in records
                if row["distribution"] == distribution
                and row["algorithm"] == name and row["status"] == "ok"
            )
            if data:
                ax.plot([x for x, _ in data], [y for _, y in data], marker="o", label=name)
        ax.set(title=distribution, xlabel="Размер массива n", ylabel="Время, с")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.grid(True, which="major", alpha=0.25)
    axes.flat[5].axis("off")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower right", bbox_to_anchor=(0.96, 0.24), fontsize=10)
    fig.suptitle(f"ЛР 4 — вариант {variant}: сравнение сортировок (5 повторов, медиана)", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    path = output_dir / f"lab04-graphs-variant{variant}.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"График: {path}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", type=int, required=True)
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    print(f"Вариант: {args.variant}, seed: {seed}")
    print(f"Python: {platform.python_version()}, система: {platform.platform()}")
    self_check()
    run_benchmarks(seed, FAST_SIZES if args.fast else SIZES, args.output_dir)


if __name__ == "__main__":
    main()
