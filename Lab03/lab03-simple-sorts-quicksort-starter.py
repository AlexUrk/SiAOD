from __future__ import annotations

import argparse
import csv
import random
import statistics
import time
from pathlib import Path


def key(x):
    return x[0] if isinstance(x, tuple) else x


def bubble_sort(a: list) -> tuple[list, int, int]:
    b = list(a)
    comparisons = swaps = 0
    for i in range(len(b) - 1):
        swapped = False
        for j in range(len(b) - 1 - i):
            comparisons += 1
            if key(b[j]) > key(b[j + 1]):
                b[j], b[j + 1] = b[j + 1], b[j]
                swaps += 1
                swapped = True
        if not swapped:
            break
    return b, comparisons, swaps


def insertion_sort(a: list) -> tuple[list, int, int]:
    b = list(a)
    comparisons = shifts = 0
    for i in range(1, len(b)):
        item = b[i]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if key(b[j]) > key(item):
                b[j + 1] = b[j]
                shifts += 1
                j -= 1
            else:
                break
        b[j + 1] = item
    return b, comparisons, shifts


def selection_sort(a: list) -> tuple[list, int, int]:
    b = list(a)
    comparisons = swaps = 0
    for i in range(len(b) - 1):
        minimum = i
        for j in range(i + 1, len(b)):
            comparisons += 1
            if key(b[j]) < key(b[minimum]):
                minimum = j
        if minimum != i:
            b[i], b[minimum] = b[minimum], b[i]
            swaps += 1
    return b, comparisons, swaps


def quick_sort(a: list, rng: random.Random | None = None) -> list:
    if rng is None:
        rng = random.Random()
    b = list(a)
    stack = [(0, len(b))]
    while stack:
        lo, hi = stack.pop()
        if hi - lo < 2:
            continue
        pivot = key(b[rng.randrange(lo, hi)])
        lt, i, gt = lo, lo, hi

        while i < gt:
            k = key(b[i])
            if k < pivot:
                b[lt], b[i] = b[i], b[lt]
                lt += 1
                i += 1
            elif k > pivot:
                gt -= 1
                b[i], b[gt] = b[gt], b[i]
            else:
                i += 1

        parts = [(lo, lt), (gt, hi)]
        parts.sort(key=lambda p: p[1] - p[0], reverse=True)
        stack.extend((left, right) for left, right in parts if right - left > 1)
    return b


def stability_demo() -> dict[str, bool]:
    pairs = [(2, "a"), (2, "b"), (1, "c")]
    stable_reference = sorted(pairs, key=key)
    print("\nСтабильность (равные ключи должны остаться в порядке a, b):")
    print("  исходный:", pairs)
    results = {}
    demos = {
        "bubble_sort": bubble_sort(pairs)[0],
        "insertion_sort": insertion_sort(pairs)[0],
        "selection_sort": selection_sort(pairs)[0],
        "quick_sort": quick_sort(pairs, random.Random(0)),
    }
    for name, result in demos.items():
        stable_on_example = result == stable_reference
        results[name] = stable_on_example
        print(f"  {name:<15} {result}  {'сохранил' if stable_on_example else 'нарушил'} порядок меток")
    return results


def make_inputs(n: int, seed: int) -> dict[str, list[int]]:
    rng = random.Random(seed + n)
    data = [rng.randint(-1_000_000, 1_000_000) for _ in range(n)]
    return {
        "упорядоченный": sorted(data),
        "случайный": data,
        "обратный": sorted(data, reverse=True),
    }


ALGORITHMS = {
    "bubble_sort": lambda a: bubble_sort(a)[0],
    "insertion_sort": lambda a: insertion_sort(a)[0],
    "selection_sort": lambda a: selection_sort(a)[0],
    "quick_sort": lambda a: quick_sort(a, random.Random(0)),
}


def is_sorted(a: list) -> bool:
    return all(a[i] <= a[i + 1] for i in range(len(a) - 1))


def self_check() -> None:
    boundary = [[], [7], [5, 5, 5, 5], [1, 2, 3, 4, 5], [5, 4, 3, 2, 1]]
    for name, fn in ALGORITHMS.items():
        for a in boundary:
            copy = list(a)
            res = fn(copy)
            assert copy == a, f"{name}: изменён исходный список"
            assert is_sorted(res), f"{name}: нарушен порядок на {a}"
            assert sorted(res) == sorted(a), f"{name}: не перестановка входа {a}"

    rng = random.Random(0)
    for _ in range(300):
        a = [rng.randint(-100, 100) for _ in range(rng.randint(0, 80))]
        expected = sorted(a)
        for name, fn in ALGORITHMS.items():
            assert fn(list(a)) == expected, f"{name}: расходится с sorted() на {a}"

    _, comparisons, _ = selection_sort([3, 1, 2, 5, 4])
    assert comparisons == 10, "selection_sort: неверный счётчик сравнений"
    print("self_check: OK")


SIZES_QUADRATIC = [500, 1_000, 2_000, 4_000, 8_000]
SIZES_QUICK = [1_000, 3_000, 10_000, 30_000, 100_000]
REPEATS = 5


def bench(fn, data: list) -> float:
    fn(list(data))
    times = []
    for _ in range(REPEATS):
        arg = list(data)
        t0 = time.perf_counter()
        fn(arg)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def save_graphs(rows: list[dict], output_dir: Path) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        print("Графики не построены: установи matplotlib командой python3 -m pip install matplotlib")
        return
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), constrained_layout=True)
    for ax, name in zip(axes.flat, ALGORITHMS):
        for cls in ["упорядоченный", "случайный", "обратный"]:
            group = [r for r in rows if r["algorithm"] == name and r["input_class"] == cls]
            ax.plot([r["n"] for r in group], [r["median_seconds"] for r in group],
                    marker="o", label=cls)
        ax.set(xlabel="Размер входа n", ylabel="Время, с", title=name)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.grid(True, which="both", alpha=0.35)
        ax.legend(fontsize=8)
    file = output_dir / "lab03-graphs.png"
    fig.savefig(file, dpi=150)
    plt.close(fig)
    print("Графики сохранены:", file)


def run_benchmarks(seed: int, fast: bool = False) -> None:
    q_sizes = [100, 200, 400, 800, 1_600] if fast else SIZES_QUADRATIC
    quick_sizes = [500, 1_500, 5_000, 15_000, 50_000] if fast else SIZES_QUICK
    plans = [
        ("bubble_sort", ALGORITHMS["bubble_sort"], q_sizes, bubble_sort),
        ("insertion_sort", ALGORITHMS["insertion_sort"], q_sizes, insertion_sort),
        ("selection_sort", ALGORITHMS["selection_sort"], q_sizes, selection_sort),
        ("quick_sort", lambda a: quick_sort(a, random.Random(seed)), quick_sizes, None),
    ]
    rows = []
    for name, fn, sizes, counted_fn in plans:
        print(f"\n{name}:", flush=True)
        for n in sizes:
            for cls, data in make_inputs(n, seed).items():
                if counted_fn is not None:
                    result, comparisons, moves = counted_fn(data)
                    assert result == sorted(data)
                else:
                    comparisons, moves = "", ""
                duration = bench(fn, data)
                rows.append({"algorithm": name, "input_class": cls, "n": n,
                             "comparisons": comparisons, "moves": moves, "median_seconds": duration})
                print(f"  n={n:>7}  вход={cls:<13} t={duration:.6f} c", flush=True)

    output_dir = Path(__file__).resolve().parent
    csv_file = output_dir / "lab03-results.csv"
    with csv_file.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print("\nТаблицы сохранены:", csv_file)
    save_graphs(rows, output_dir)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    ap.add_argument("--fast", action="store_true", help="быстрый режим с пятью меньшими размерами")
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check()
    stability_demo()
    run_benchmarks(seed, fast=args.fast)


if __name__ == "__main__":
    main()
