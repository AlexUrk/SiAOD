#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 5: BST — вставка, поиск, удаление, обходы, верификация и замеры."""

from __future__ import annotations

import argparse
import csv
import math
import platform
import random
import statistics
import time
from pathlib import Path

from bst import BST

SIZES = [1_000, 3_000, 10_000, 30_000, 100_000]
REPEATS = 5
QUERIES = 1_000


def build(keys) -> BST:
    tree = BST()
    for key in keys:
        tree.insert(key)
    return tree


def check_known_cases() -> None:
    empty = BST()
    assert empty.in_order() == empty.pre_order() == empty.post_order() == []
    assert empty.level_order() == []
    assert empty.size() == 0 and empty.height() == -1
    assert not empty.search(1)
    empty.delete(1)
    assert empty.check_invariant()

    single = build([7, 7])
    assert single.size() == 1 and single.height() == 0
    assert single.in_order() == [7] and single.search(7)
    single.delete(7)
    assert single.root is None and single.size() == 0

    tree = build([4, 2, 6, 1, 3, 5, 7])
    assert tree.in_order() == [1, 2, 3, 4, 5, 6, 7]
    assert tree.pre_order() == [4, 2, 1, 3, 6, 5, 7]
    assert tree.post_order() == [1, 3, 2, 5, 7, 6, 4]
    assert tree.level_order() == [4, 2, 6, 1, 3, 5, 7]
    assert tree.height() == 2 and tree.size() == 7
    assert tree.check_invariant()
    tree.insert(4)
    assert tree.size() == 7

    cases = [
        ([5, 2, 8, 1, 3], 1, [2, 3, 5, 8]),  # лист
        ([5, 2, 8, 1], 2, [1, 5, 8]),     # один ребёнок
        ([5, 2, 8, 1, 3], 5, [1, 2, 3, 8]),  # два ребёнка, корень
        ([50, 30, 70, 60, 80, 65], 50, [30, 60, 65, 70, 80]),
        ([50, 30, 70, 60, 80, 65], 70, [30, 50, 60, 65, 80]),
        ([5, 2, 8], 123, [2, 5, 8]),     # отсутствующий ключ
    ]
    for keys, removed, expected in cases:
        tree = build(keys)
        tree.delete(removed)
        assert tree.in_order() == expected, (keys, removed, tree.in_order())
        assert tree.check_invariant()
        assert tree.size() == len(expected)

    chain = build(range(50))
    assert chain.height() == 49 and chain.size() == 50
    assert chain.check_invariant()
    assert chain.in_order() == list(range(50))


def check_against_reference(seed: int, runs: int = 300, steps: int = 80) -> int:
    rng = random.Random(seed)
    count = 0
    for _ in range(runs):
        tree = BST()
        expected: set[int] = set()
        for _ in range(steps):
            key = rng.randint(-120, 120)
            if rng.random() < 0.57:
                tree.insert(key)
                expected.add(key)
            else:
                tree.delete(key)
                expected.discard(key)
            count += 1
            ordered = sorted(expected)
            assert tree.in_order() == ordered
            assert tree.check_invariant()
            assert tree.size() == len(expected)
            assert all(tree.search(q) == (q in expected)
                       for q in (key, rng.randint(-120, 120)))
        for traversal in (tree.pre_order(), tree.post_order(), tree.level_order()):
            assert sorted(traversal) == sorted(expected)
        if expected:
            assert 0 <= tree.height() <= len(expected) - 1
        else:
            assert tree.height() == -1
    return count


def self_check(seed: int) -> int:
    check_known_cases()
    commands = check_against_reference(seed)
    print(f"self_check: OK ({commands} random commands, 300 sequences)")
    return commands


def bench(fn, repeats: int = REPEATS) -> float:
    fn()
    elapsed = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        elapsed.append(time.perf_counter() - start)
    return statistics.median(elapsed)


def run_benchmarks(seed: int, sizes: list[int], queries_count: int,
                   output: Path, repeats: int = REPEATS) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    print(f"{'n':>8} {'h(BST)':>7} {'t_bst, s':>11} {'t_list, s':>11} {'list/BST':>10}")
    for n in sizes:
        keys = rng.sample(range(10 * n), n)
        existing = rng.choices(keys, k=queries_count // 2)
        missing = [10 * n + rng.randrange(10 * n) for _ in range(queries_count - len(existing))]
        queries = existing + missing
        rng.shuffle(queries)
        tree = build(keys)
        assert tree.size() == n and tree.check_invariant()
        assert all(tree.search(q) == (q in keys) for q in queries[:25])

        def search_bst() -> None:
            for q in queries:
                tree.search(q)

        def search_list() -> None:
            for q in queries:
                q in keys

        bst_t = bench(search_bst, repeats)
        list_t = bench(search_list, repeats)
        row = dict(n=n, height=tree.height(), queries=queries_count,
                   repeats=repeats, bst_seconds=bst_t, list_seconds=list_t,
                   list_over_bst=(list_t / bst_t if bst_t else float('nan')))
        rows.append(row)
        print(f"{n:>8} {row['height']:>7} {bst_t:>11.6f} {list_t:>11.6f} "
              f"{row['list_over_bst']:>10.2f}")
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def make_graph(rows: list[dict], output: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ns = [r["n"] for r in rows]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.5))
    a.plot(ns, [r["bst_seconds"] for r in rows], "o-", label="BST")
    a.plot(ns, [r["list_seconds"] for r in rows], "s-", label="list in")
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlabel("Number of keys n")
    a.set_ylabel("Median search time, s")
    a.set_title("Search time — log-log")
    a.grid(True, which="both", alpha=.3)
    a.legend()
    b.plot([math.log2(n) for n in ns], [r["height"] for r in rows], "o-")
    b.set_xlabel("log2(n)")
    b.set_ylabel("BST height (edges)")
    b.set_title("BST height vs log2(n)")
    b.grid(True, alpha=.3)
    fig.suptitle("BST vs list | variant 2, seed 32")
    fig.tight_layout()
    fig.savefig(output, dpi=170)
    fig.savefig(output.with_suffix(".svg"))
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", type=int, required=True)
    parser.add_argument("--fast", action="store_true", help="быстрые замеры")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    print(f"variant={args.variant}, seed={seed}, python={platform.python_version()}")
    self_check(seed)
    sizes = [500, 1000, 2000, 4000, 8000, 16000] if args.fast else SIZES
    queries = 300 if args.fast else QUERIES
    args.output.mkdir(parents=True, exist_ok=True)
    csv_path = args.output / f"lab05-results-variant{args.variant}.csv"
    graph_path = args.output / f"lab05-graphs-variant{args.variant}.png"
    rows = run_benchmarks(seed, sizes, queries, csv_path)
    make_graph(rows, graph_path)
    print(f"Saved: {csv_path}\nSaved: {graph_path}")


if __name__ == "__main__":
    main()
