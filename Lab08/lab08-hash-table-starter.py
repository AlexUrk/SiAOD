#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 8. Хеш-таблица с цепочками, rehash и сравнение с dict."""

from __future__ import annotations

import argparse
import csv
import random
import statistics
import string
import time
from collections import Counter
from pathlib import Path


P = 31


def poly_hash(key: str, mod: int) -> int:
    h = 0
    for char in key:
        h = (h * P + ord(char)) % mod
    return h


def bad_hash(key: str, mod: int) -> int:
    return (ord(key[0]) if key else 0) % mod


class HashTable:
    """Хеш-таблица с отдельными цепочками, без повторяющихся ключей."""

    INITIAL_CAPACITY = 8

    def __init__(self, capacity: int = INITIAL_CAPACITY, hash_fn=poly_hash,
                 max_load_factor: float = 0.75) -> None:
        if capacity <= 0:
            raise ValueError("capacity должна быть положительной")
        if max_load_factor <= 0:
            raise ValueError("max_load_factor должна быть положительной")
        self._buckets: list[list[tuple[str, object]]] = [[] for _ in range(capacity)]
        self._size = 0
        self._hash_fn = hash_fn
        self._max_load_factor = max_load_factor

    def _bucket_index(self, key: str) -> int:
        return self._hash_fn(key, len(self._buckets))

    @property
    def load_factor(self) -> float:
        return self._size / len(self._buckets)

    def put(self, key: str, value: object) -> None:
        bucket = self._buckets[self._bucket_index(key)]
        for i, (existing, _) in enumerate(bucket):
            if existing == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1
        if self.load_factor > self._max_load_factor:
            self._rehash()

    def get(self, key: str, default: object = None) -> object:
        for stored_key, value in self._buckets[self._bucket_index(key)]:
            if stored_key == key:
                return value
        return default

    def delete(self, key: str) -> None:
        bucket = self._buckets[self._bucket_index(key)]
        for i, (stored_key, _) in enumerate(bucket):
            if stored_key == key:
                bucket.pop(i)
                self._size -= 1
                return
        raise KeyError(key)

    def __len__(self) -> int:
        return self._size

    def _rehash(self) -> None:
        previous = self._buckets
        self._buckets = [[] for _ in range(2 * len(previous))]
        for bucket in previous:
            for key, value in bucket:
                self._buckets[self._bucket_index(key)].append((key, value))

    def chain_lengths(self) -> list[int]:
        return [len(bucket) for bucket in self._buckets]


def check_invariants(table: HashTable) -> None:
    seen: set[str] = set()
    count = 0
    n = len(table._buckets)
    for i, bucket in enumerate(table._buckets):
        for key, value in bucket:
            assert table._hash_fn(key, n) == i
            assert key not in seen
            assert table.get(key) == value
            seen.add(key)
            count += 1
    assert count == len(table)
    assert sum(table.chain_lengths()) == len(table)


def random_keys(rng: random.Random, n: int, length: int = 8) -> list[str]:
    seen: set[str] = set()
    keys: list[str] = []
    while len(keys) < n:
        key = "".join(rng.choice(string.ascii_lowercase) for _ in range(length))
        if key not in seen:
            keys.append(key)
            seen.add(key)
    return keys


def self_check(seed: int = 32) -> None:
    table = HashTable()
    assert len(table) == 0
    assert table.get("unknown", 3) == 3
    table.put("a", 1)
    table.put("a", 2)
    assert len(table) == 1 and table.get("a") == 2
    table.delete("a")
    assert len(table) == 0
    try:
        table.delete("a")
        raise AssertionError("Удаление отсутствующего ключа не дало KeyError")
    except KeyError:
        pass

    for fn in (poly_hash, bad_hash):
        table = HashTable(hash_fn=fn)
        for key in random_keys(random.Random(seed), 300):
            table.put(key, key)
        assert table.load_factor <= 0.75
        check_invariants(table)

    table = HashTable(capacity=1)
    for i in range(150):
        table.put(f"test-{i}", i)
    assert all(table.get(f"test-{i}") == i for i in range(150))
    check_invariants(table)

    rng = random.Random(seed)
    keys = random_keys(rng, 80)
    for fn in (poly_hash, bad_hash):
        table, reference = HashTable(hash_fn=fn), {}
        for _ in range(3500):
            key = rng.choice(keys)
            op = rng.random()
            if op < 0.5:
                value = rng.randint(-1000, 1000)
                table.put(key, value)
                reference[key] = value
            elif op < 0.8:
                assert table.get(key, "missing") == reference.get(key, "missing")
            else:
                if key in reference:
                    table.delete(key)
                    del reference[key]
                else:
                    try:
                        table.delete(key)
                        raise AssertionError("Удаление отсутствующего ключа")
                    except KeyError:
                        pass
            assert len(table) == len(reference)
            # Проверка после каждого изменения, а не только в конце.
            if op < 0.5 or op >= 0.8:
                check_invariants(table)
        assert {k: table.get(k) for k in reference} == reference
    print("self_check: OK (7000 случайных операций, инварианты, rehash)")


ALPHAS = [0.1, 0.25, 0.5, 0.75, 1.0, 2.0]
CAPACITY = 4096
N_PROBES = 1000
REPEATS = 5


def bench(fn, repeats: int = REPEATS) -> float:
    fn()
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - t0)
    return statistics.median(samples)


def chain_length_experiment(seed: int, n_keys: int = 2000,
                            capacity: int = 512) -> tuple[list[dict], list[int], list[int]]:
    keys = random_keys(random.Random(seed), n_keys)
    rows = []
    samples = {}
    for name, fn in (("poly_hash", poly_hash), ("bad_hash", bad_hash)):
        table = HashTable(capacity=capacity, hash_fn=fn,
                          max_load_factor=float("inf"))
        for key in keys:
            table.put(key, 0)
        check_invariants(table)
        lengths = table.chain_lengths()
        samples[name] = lengths
        rows.append({
            "hash_function": name,
            "keys": n_keys,
            "capacity": capacity,
            "alpha": f"{table.load_factor:.5f}",
            "max_chain": max(lengths),
            "empty_buckets": lengths.count(0),
            "mean_chain": f"{statistics.mean(lengths):.5f}",
            "variance_chain": f"{statistics.pvariance(lengths):.5f}",
        })
        print(f"{name}: max={max(lengths)} пустых={lengths.count(0)}/{capacity}")
    return rows, samples["poly_hash"], samples["bad_hash"]


def run_benchmarks(seed: int, capacity: int = CAPACITY,
                   n_probes: int = N_PROBES) -> list[dict]:
    rng = random.Random(seed)
    results = []
    for alpha in ALPHAS:
        n = int(capacity * alpha)
        keys = random_keys(rng, n)
        table = HashTable(capacity=capacity, max_load_factor=float("inf"))
        etalon: dict[str, int] = {}
        for i, key in enumerate(keys):
            table.put(key, i)
            etalon[key] = i
        assert abs(table.load_factor - n / capacity) < 1e-12
        probes = [rng.choice(keys) for _ in range(n_probes)]

        def table_get() -> None:
            for key in probes:
                table.get(key)

        def dict_get() -> None:
            for key in probes:
                etalon.get(key)

        def table_put() -> None:
            for key in probes:
                table.put(key, 0)

        def dict_put() -> None:
            for key in probes:
                etalon[key] = 0

        for name, op, fn in (
            ("HashTable", "get", table_get),
            ("dict", "get", dict_get),
            ("HashTable", "put_update", table_put),
            ("dict", "put_update", dict_put),
        ):
            microseconds = bench(fn) / n_probes * 1_000_000
            results.append({
                "variant": seed - 30, "seed": seed, "alpha": alpha,
                "capacity": capacity, "keys": n,
                "implementation": name, "operation": op,
                "microseconds_per_operation": f"{microseconds:.6f}",
            })
            print(f"alpha={alpha:4} {name:9} {op:10} "
                  f"{microseconds:.4f} us/op", flush=True)
        # Отдельно измеряем вставку новых ключей при исходной загрузке α.
        new_keys = random_keys(rng, max(10, int(capacity * 0.05)))
        used = set(keys)
        new_keys = [key for key in new_keys if key not in used]
        for name in ("HashTable", "dict"):
            samples = []
            for run in range(REPEATS + 1):
                if name == "HashTable":
                    target = HashTable(capacity=capacity,
                                       max_load_factor=float("inf"))
                    target._buckets = [bucket.copy() for bucket in table._buckets]
                    target._size = len(table)
                else:
                    target = etalon.copy()
                t0 = time.perf_counter()
                for key in new_keys:
                    if name == "HashTable":
                        target.put(key, 0)
                    else:
                        target[key] = 0
                elapsed = time.perf_counter() - t0
                if run > 0:
                    samples.append(elapsed)
            micros = statistics.median(samples) / len(new_keys) * 1_000_000
            results.append({
                "variant": seed - 30, "seed": seed, "alpha": alpha,
                "capacity": capacity, "keys": n,
                "implementation": name, "operation": "put_insert",
                "microseconds_per_operation": f"{micros:.6f}",
            })
            print(f"alpha={alpha:4} {name:9} put_insert "
                  f"{micros:.4f} us/op", flush=True)
        check_invariants(table)
    return results


def draw_graphs(chain_good: list[int], chain_bad: list[int],
                rows: list[dict], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(13, 4), layout="constrained")
    for ax, lengths, name in zip(
        axes, (chain_good, chain_bad), ("poly_hash", "bad_hash")
    ):
        hist = Counter(lengths)
        ax.bar(sorted(hist), [hist[k] for k in sorted(hist)], width=0.8)
        ax.set_title(name)
        ax.set_xlabel("Длина цепочки")
        ax.set_ylabel("Количество бакетов")
        ax.grid(axis="y", alpha=0.2)
    fig.suptitle("ЛР №8: длины цепочек для 2000 ключей, 512 бакетов")
    fig.savefig(path / "lab08-chains-variant2.png", dpi=170)
    fig.savefig(path / "lab08-chains-variant2.svg")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4), layout="constrained")
    for ax, op in zip(axes, ("get", "put_insert")):
        for implementation in ("HashTable", "dict"):
            points = sorted(
                (float(r["alpha"]), float(r["microseconds_per_operation"]))
                for r in rows
                if r["operation"] == op and r["implementation"] == implementation
            )
            ax.plot([p[0] for p in points], [p[1] for p in points],
                    marker="o", label=implementation)
        ax.set_xlabel("Коэффициент загрузки α")
        ax.set_ylabel("Время, мкс/операция")
        ax.set_title("get" if op == "get" else "put (вставка нового ключа)")
        ax.grid(alpha=0.2)
        ax.legend()
    fig.suptitle("ЛР №8: время операции в зависимости от α")
    fig.savefig(path / "lab08-timings-variant2.png", dpi=170)
    fig.savefig(path / "lab08-timings-variant2.svg")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", type=int, required=True)
    parser.add_argument("--fast", action="store_true")
    args = parser.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check(seed)
    destination = Path(__file__).resolve().parent
    capacity = 512 if args.fast else CAPACITY
    probes = 200 if args.fast else N_PROBES
    chain_rows, good, bad = chain_length_experiment(seed)
    result_rows = run_benchmarks(seed, capacity, probes)
    suffix = "-fast" if args.fast else ""
    with (destination / f"lab08-results-variant2{suffix}.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=result_rows[0].keys())
        writer.writeheader()
        writer.writerows(result_rows)
    with (destination / f"lab08-chain-stats-variant2{suffix}.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=chain_rows[0].keys())
        writer.writeheader()
        writer.writerows(chain_rows)
    # fast-режим не перезаписывает исходные графики.
    if args.fast:
        path = destination / "fast_graphs"
        path.mkdir(exist_ok=True)
    else:
        path = destination
    draw_graphs(good, bad, result_rows, path)


if __name__ == "__main__":
    main()
