#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import csv
import math
import random
import statistics
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class Node:
    key: int
    left: Node | None = None
    right: Node | None = None


class BST:
    def __init__(self) -> None:
        self.root: Node | None = None
        self.size = 0
        self.insert_comparisons = 0

    def insert(self, key: int) -> bool:
        if self.root is None:
            self.root = Node(key)
            self.size += 1
            return True

        current = self.root
        while True:
            self.insert_comparisons += 1
            if key == current.key:
                return False
            if key < current.key:
                if current.left is None:
                    current.left = Node(key)
                    break
                current = current.left
            else:
                if current.right is None:
                    current.right = Node(key)
                    break
                current = current.right
        self.size += 1
        return True

    def search_steps(self, key: int) -> int:
        steps = 0
        current = self.root
        while current is not None:
            steps += 1
            if key == current.key:
                return steps
            current = current.left if key < current.key else current.right
        return steps

    def in_order(self) -> list[int]:
        result: list[int] = []
        stack: list[Node] = []
        current = self.root
        while current is not None or stack:
            while current is not None:
                stack.append(current)
                current = current.left
            current = stack.pop()
            result.append(current.key)
            current = current.right
        return result

    def measure(self) -> tuple[int, float, int | None]:
        if self.root is None:
            return -1, 0.0, None
        queue = deque([(self.root, 0)])
        total_depth = 0
        count = 0
        height = 0
        deepest_key = self.root.key
        while queue:
            node, depth = queue.popleft()
            count += 1
            total_depth += depth
            if depth > height:
                height = depth
                deepest_key = node.key
            if node.left is not None:
                queue.append((node.left, depth + 1))
            if node.right is not None:
                queue.append((node.right, depth + 1))
        assert count == self.size
        return height, total_depth / count, deepest_key


def make_keys(n: int, seed: int) -> dict[str, list[int]]:
    ordered = list(range(1, n + 1))
    shuffled = ordered.copy()
    random.Random(seed + n).shuffle(shuffled)
    return {"random": shuffled, "ordered": ordered}


def verify(seed: int) -> None:
    empty = BST()
    assert empty.measure() == (-1, 0.0, None)
    assert empty.in_order() == []
    assert empty.search_steps(7) == 0

    one = BST()
    assert one.insert(7)
    assert not one.insert(7)
    assert one.size == 1
    assert one.measure() == (0, 0.0, 7)
    assert one.in_order() == [7]
    assert one.search_steps(7) == 1

    balanced = BST()
    for key in [2, 1, 3]:
        balanced.insert(key)
    h, mean, _ = balanced.measure()
    assert h == 1 and math.isclose(mean, 2 / 3)
    assert balanced.in_order() == [1, 2, 3]

    for n in [2, 3, 5, 16, 125, 500]:
        chain = BST()
        for key in range(1, n + 1):
            chain.insert(key)
        height, avg, deepest = chain.measure()
        assert height == n - 1
        assert math.isclose(avg, (n - 1) / 2)
        assert deepest == n
        assert chain.search_steps(n) == n
        assert chain.insert_comparisons == n * (n - 1) // 2
        assert chain.in_order() == list(range(1, n + 1))

    rng = random.Random(seed)
    for _ in range(300):
        n = rng.randrange(0, 81)
        values = rng.sample(range(-1000, 1000), n)
        tree = BST()
        for value in values:
            assert tree.insert(value)
        original = values.copy()
        assert tree.in_order() == sorted(values)
        assert values == original
        height, avg, deepest = tree.measure()
        assert (height == -1) == (n == 0)
        assert 0 <= avg <= max(0, height)
        if n:
            assert deepest in values
            assert tree.search_steps(deepest) == height + 1
            assert tree.search_steps(values[0]) >= 1
        assert tree.search_steps(2001) <= max(0, height + 1)
    print("self_check: OK (300 random cases, boundary and analytical checks)")


def measure_experiment(seed: int, sizes: list[int]) -> list[dict]:
    rows = []
    for n in sizes:
        for input_type, keys in make_keys(n, seed).items():
            tree = BST()
            t0 = time.perf_counter()
            for key in keys:
                tree.insert(key)
            seconds = time.perf_counter() - t0
            height, avg, deepest = tree.measure()
            assert tree.in_order() == sorted(keys)
            if input_type == "ordered":
                assert height == n - 1
                assert math.isclose(avg, (n - 1) / 2)
            row = {
                "variant": seed - 30,
                "seed": seed,
                "n": n,
                "input": input_type,
                "height_edges": height,
                "average_depth_edges": round(avg, 6),
                "insert_comparisons": tree.insert_comparisons,
                "deepest_search_steps": tree.search_steps(deepest) if deepest is not None else 0,
                "build_seconds": round(seconds, 6),
            }
            rows.append(row)
            print(f"n={n:5} input={input_type:7} height={height:5} avg_depth={avg:8.3f} "+
                  f"insert_comparisons={tree.insert_comparisons:>10}")
    return rows


def save_csv(rows: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def make_graph(rows: list[dict], path: Path) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise SystemExit("Install matplotlib: python3 -m pip install matplotlib") from exc

    random_rows = [r for r in rows if r["input"] == "random"]
    ordered_rows = [r for r in rows if r["input"] == "ordered"]
    ns = [r["n"] for r in random_rows]
    log_ns = [math.log2(n) for n in ns]
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8), dpi=160,
                             gridspec_kw={"width_ratios": [1.35, 1.0]})
    for row_index, (field, label, reference) in enumerate([
        ("height_edges", "Height, edges", [n - 1 for n in ns]),
        ("average_depth_edges", "Average depth, edges", [(n - 1) / 2 for n in ns]),
    ]):
        random_y = [r[field] for r in random_rows]
        ordered_y = [r[field] for r in ordered_rows]
        whole, zoom = axes[row_index]
        whole.plot(ns, random_y, "o-", label="Random insertion")
        whole.plot(ns, ordered_y, "s-", label="Ordered insertion")
        whole.plot(ns, log_ns, "--", label="log2(n)")
        whole.plot(ns, reference, ":", label="n-1" if row_index == 0 else "(n-1)/2")
        whole.set_title(label + " — full range")
        whole.set_ylabel(label)
        whole.set_xlabel("Number of nodes n")
        whole.grid(alpha=.22)
        whole.legend(fontsize=8, loc="upper left")

        zoom.plot(ns, random_y, "o-", label="Random insertion")
        zoom.plot(ns, log_ns, "--", label="log2(n)")
        zoom.plot(ns, [1.44 * v for v in log_ns], ":", label="1.44 log2(n) (AVL guide)")
        zoom.set_title(label + " — logarithmic scale detail")
        zoom.set_xlabel("Number of nodes n")
        zoom.set_ylabel(label)
        zoom.grid(alpha=.22)
        zoom.legend(fontsize=8, loc="upper left")
    fig.suptitle("BST height and average depth | variant " + str(rows[0]["variant"]) +
                 ", seed=" + str(rows[0]["seed"]))
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="BST height and depth experiment")
    parser.add_argument("--variant", type=int, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    seed = 30 + args.variant
    verify(seed)
    if args.verify_only:
        return
    sizes = [125, 250, 500, 1000, 2000, 4000, 8000]
    rows = measure_experiment(seed, sizes)
    args.output.mkdir(parents=True, exist_ok=True)
    csv_path = args.output / "dz02-results-variant2.csv" if args.variant == 2 else args.output / f"dz02-results-variant{args.variant}.csv"
    graph_path = args.output / "dz02-graphs-variant2.png" if args.variant == 2 else args.output / f"dz02-graphs-variant{args.variant}.png"
    save_csv(rows, csv_path)
    make_graph(rows, graph_path)
    print(f"Saved: {csv_path}\nSaved: {graph_path}")


if __name__ == "__main__":
    main()
