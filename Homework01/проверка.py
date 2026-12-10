"""ДЗ 1. Четыре шага проверки сортировки до и после исправления."""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import platform
import random
import statistics
import time
from collections import Counter
from pathlib import Path

AI_CODE_PATH = Path(__file__).with_name("dz01-ai-code.py")
FIXED_CODE_PATH = Path(__file__).with_name("dz01-ai-code-fixed.py")
SIZES = [125, 250, 500, 1000, 2000, 4000, 8000]
REPEATS = 5
INPUT_KINDS = ("random", "sorted", "reversed")


def load_quicksort(path=AI_CODE_PATH):
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.quicksort


quicksort = load_quicksort()


def is_sorted(a: list[int]) -> bool:
    return all(a[i] <= a[i + 1] for i in range(len(a) - 1))


def same_multiset(a: list[int], b: list[int]) -> bool:
    return Counter(a) == Counter(b)


def check_invariants(original: list[int], result: list[int]) -> list[str]:
    violations = []
    if not is_sorted(result):
        violations.append("Нарушена неубывающая упорядоченность")
    if not same_multiset(original, result):
        violations.append("Не совпадают мультимножества элементов")
    return violations


def representative_cases(rng: random.Random) -> list[tuple[str, list[int]]]:
    return [
        ("empty", []),
        ("single", [7]),
        ("two_distinct", [2, 1]),
        ("two_equal", [2, 2]),
        ("all_equal", [5] * 12),
        ("already_sorted", list(range(20))),
        ("reversed", list(range(20, 0, -1))),
        ("duplicates_negative", [3, -1, 3, 0, -1, 2, 2, -3]),
        ("random_with_duplicates", [rng.randint(-7, 7) for _ in range(50)]),
        ("random_negatives", [rng.randint(-100, 100) for _ in range(50)]),
        ("sorted_long", list(range(1500))),
        ("reversed_long", list(range(1500, 0, -1))),
    ]


def safe_sort(fn, data):
    original = list(data)
    try:
        argument = list(data)
        result = fn(argument)
    except RecursionError:
        return {"status": "RecursionError", "violations": ["RecursionError"], "output": None}
    except Exception as exc:
        return {"status": type(exc).__name__, "violations": [type(exc).__name__], "output": None}
    violations = check_invariants(original, result)
    if argument != original:
        violations.append("Исходный список изменён")
    if result != sorted(original):
        if "Не совпадают мультимножества элементов" not in violations and not violations:
            violations.append("Расхождение с sorted()")
    return {"status": "OK" if not violations else "FAIL", "violations": violations, "output": result}


def run_representative_tests(rng: random.Random, fn=quicksort):
    rows = []
    for name, data in representative_cases(rng):
        result = safe_sort(fn, data)
        rows.append({"case": name, "n": len(data), "status": result["status"],
                     "violations": result["violations"],
                     "input": data if len(data) <= 25 else None,
                     "output": result["output"] if len(data) <= 25 else None})
        print(f"  {name:<24} n={len(data):>5}  {result['status']:<15}  {', '.join(result['violations'])}")
    return rows


def compare_with_reference(rng: random.Random, runs: int = 300, fn=quicksort):
    mismatches = []
    sizes = [0, 1, 2, 3, 5, 8, 13, 21, 34, 55, 80]
    for index in range(runs):
        n = sizes[index % len(sizes)]
        data = [rng.randint(-25, 25) for _ in range(n)]
        result = safe_sort(fn, data)
        if result["status"] != "OK":
            mismatches.append({"test": index + 1, "input": data,
                               "expected": sorted(data), "actual": result["output"],
                               "status": result["status"]})
    minimal = min(mismatches, key=lambda x: (len(x["input"]), x["input"])) if mismatches else None
    print(f"  mismatches: {len(mismatches)}/{runs}")
    if minimal:
        print(f"  smallest observed: {minimal['input']} => {minimal['actual']} instead of {minimal['expected']}")
    return {"runs": runs, "mismatch_count": len(mismatches), "minimal": minimal,
            "first_examples": mismatches[:5]}


def make_input(rng: random.Random, n: int, kind: str) -> list[int]:
    a = [rng.randint(-1000, 1000) for _ in range(n)]
    if kind == "sorted":
        a.sort()
    elif kind == "reversed":
        a.sort(reverse=True)
    return a


def bench(fn, data: list[int]) -> float:
    fn(list(data))
    times = []
    for _ in range(REPEATS):
        arg = list(data)
        start = time.perf_counter()
        fn(arg)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def run_benchmarks(seed: int, algorithms: dict, sizes=None):
    sizes = sizes or SIZES
    datasets = {}
    rng = random.Random(seed)
    for kind in INPUT_KINDS:
        for n in sizes:
            datasets[(kind, n)] = make_input(rng, n, kind)
    rows = []
    for version, fn in algorithms.items():
        print(f"\nbenchmark: {version}")
        for kind in INPUT_KINDS:
            for n in sizes:
                data = datasets[(kind, n)]
                try:
                    elapsed = bench(fn, data)
                    status = "OK"
                except RecursionError:
                    elapsed, status = None, "RecursionError"
                rows.append({"version": version, "kind": kind, "n": n,
                             "median_seconds": elapsed, "status": status})
                t_text = f"{elapsed:.6f} s" if elapsed is not None else status
                print(f"  {kind:<9} n={n:>5}: {t_text}")
    return rows


def self_check() -> None:
    assert is_sorted([]) and is_sorted([7]) and is_sorted([1, 2, 2, 3])
    assert not is_sorted([3, 1, 2])
    assert same_multiset([], []) and same_multiset([2, 1, 2], [1, 2, 2])
    assert not same_multiset([1, 1, 2], [1, 2, 2])
    rng = random.Random(0)
    for _ in range(100):
        a = [rng.randint(-20, 20) for _ in range(rng.randint(0, 30))]
        assert is_sorted(sorted(a)) and same_multiset(a, sorted(a))
    print("self_check: OK")


def write_graph(rows, destination, variant):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    labels = {"random": "Random", "sorted": "Sorted", "reversed": "Reversed"}
    for ax, kind in zip(axes, INPUT_KINDS):
        for version in ("original", "fixed"):
            selection = [r for r in rows if r["kind"] == kind and r["version"] == version
                         and r["median_seconds"] is not None]
            if selection:
                ax.plot([r["n"] for r in selection],
                        [r["median_seconds"] for r in selection],
                        marker="o", label=version)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(labels[kind])
        ax.set_xlabel("Input size n (log)")
        ax.set_ylabel("Median time, s (log)")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend()
    fig.suptitle(f"Homework 1 | Original vs fixed QuickSort | seed {30 + variant}")
    fig.tight_layout()
    fig.savefig(destination, dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", type=int, required=True)
    parser.add_argument("--fast", action="store_true", help="shortened benchmark series")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()

    seed = 30 + args.variant
    random.seed(seed)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    self_check()
    algorithms = {"original": quicksort, "fixed": load_quicksort(FIXED_CODE_PATH)}
    checks = {}
    for version, fn in algorithms.items():
        print(f"\nverification: {version}")
        checks[version] = {
            "representative": run_representative_tests(random.Random(seed), fn),
            "reference": compare_with_reference(random.Random(seed), 300, fn),
        }

    sizes = [50, 100, 200, 400, 800, 1600] if args.fast else SIZES
    rows = run_benchmarks(seed, algorithms, sizes)
    csv_path = args.output_dir / f"dz01-benchmarks-variant{args.variant}.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["version", "kind", "n", "median_seconds", "status"])
        writer.writeheader()
        writer.writerows(rows)
    graph_path = args.output_dir / f"dz01-graphs-variant{args.variant}.png"
    write_graph(rows, graph_path, args.variant)
    summary_path = args.output_dir / f"dz01-summary-variant{args.variant}.json"
    summary_path.write_text(json.dumps({
        "variant": args.variant, "seed": seed, "sizes": sizes, "repeats": REPEATS,
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "processor": platform.processor()},
        "checks": checks, "benchmarks": rows,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved: {csv_path.name}, {graph_path.name}, {summary_path.name}")


if __name__ == "__main__":
    main()
