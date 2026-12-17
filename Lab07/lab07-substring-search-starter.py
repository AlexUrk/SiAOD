#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 7. Поиск подстрок: наивный, КМП, Рабин–Карп и Бойер–Мур."""

from __future__ import annotations

import argparse
import csv
import random
import statistics
import time
from pathlib import Path


# Результат каждого алгоритма: (все позиции вхождений, сравнения символов).
def naive_search(text: str, pattern: str) -> tuple[list[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    positions, comparisons = [], 0
    for start in range(n - m + 1):
        for j in range(m):
            comparisons += 1
            if text[start + j] != pattern[j]:
                break
        else:
            positions.append(start)
    return positions, comparisons


def prefix_function(pattern: str) -> list[int]:
    pi = [0] * len(pattern)
    for i in range(1, len(pattern)):
        j = pi[i - 1]
        while j > 0 and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j
    return pi


def kmp_search(text: str, pattern: str) -> tuple[list[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    pi = prefix_function(pattern)
    positions, comparisons, j = [], 0, 0
    for i, char in enumerate(text):
        while j > 0:
            comparisons += 1
            if char == pattern[j]:
                break
            j = pi[j - 1]
        if j == 0:
            comparisons += 1
            matches = char == pattern[0]
        else:
            matches = True  # символы уже сравнивались в цикле
        if matches:
            j += 1
        if j == m:
            positions.append(i - m + 1)
            j = pi[j - 1]
    return positions, comparisons


def rabin_karp_search(
    text: str, pattern: str, base: int = 256, mod: int = 1_000_000_007
) -> tuple[list[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    if mod <= 1:
        raise ValueError("mod должен быть больше 1")
    high_power = pow(base, m - 1, mod)
    pattern_hash = window_hash = 0
    for i in range(m):
        pattern_hash = (pattern_hash * base + ord(pattern[i])) % mod
        window_hash = (window_hash * base + ord(text[i])) % mod
    positions, comparisons = [], 0
    for start in range(n - m + 1):
        if window_hash == pattern_hash:
            for j in range(m):
                comparisons += 1
                if text[start + j] != pattern[j]:
                    break
            else:
                positions.append(start)
        if start < n - m:
            outgoing = ord(text[start]) * high_power
            incoming = ord(text[start + m])
            window_hash = ((window_hash - outgoing) * base + incoming) % mod
    return positions, comparisons


def bad_char_table(pattern: str) -> dict[str, int]:
    return {char: i for i, char in enumerate(pattern)}


def good_suffix_shifts(pattern: str) -> list[int]:
    """Таблица сдвигов сильной эвристики хорошего суффикса."""
    m = len(pattern)
    shifts = [0] * (m + 1)
    border = [0] * (m + 1)
    i, j = m, m + 1
    border[i] = j
    while i > 0:
        while j <= m and pattern[i - 1] != pattern[j - 1]:
            if shifts[j] == 0:
                shifts[j] = j - i
            j = border[j]
        i -= 1
        j -= 1
        border[i] = j
    j = border[0]
    for i in range(m + 1):
        if shifts[i] == 0:
            shifts[i] = j
        if i == j:
            j = border[j]
    return shifts


def boyer_moore_search(text: str, pattern: str) -> tuple[list[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    last = bad_char_table(pattern)
    shifts = good_suffix_shifts(pattern)
    positions, comparisons, start = [], 0, 0
    while start <= n - m:
        j = m - 1
        while j >= 0:
            comparisons += 1
            if pattern[j] != text[start + j]:
                break
            j -= 1
        if j < 0:
            positions.append(start)
            start += max(1, shifts[0])
        else:
            bad_shift = j - last.get(text[start + j], -1)
            start += max(1, bad_shift, shifts[j + 1])
    return positions, comparisons


def reference_occurrences(text: str, pattern: str) -> list[int]:
    if not pattern:
        return []
    result = []
    index = text.find(pattern)
    while index != -1:
        result.append(index)
        index = text.find(pattern, index + 1)
    return result


ALGORITHMS = [
    ("naive", naive_search),
    ("kmp", kmp_search),
    ("rabin_karp", rabin_karp_search),
    ("boyer_moore", boyer_moore_search),
]


def self_check(seed: int = 32) -> None:
    assert prefix_function("abcabcd") == [0, 0, 0, 1, 2, 3, 0]
    assert prefix_function("aabaaab") == [0, 1, 0, 1, 2, 2, 3]
    cases = [
        ("", ""), ("", "a"), ("abc", ""), ("abc", "abc"),
        ("abc", "abcd"), ("aaaa", "aa"), ("aaaaaa", "aaa"),
        ("abababab", "abab"), ("abcabcabc", "abc"),
        ("aabaacaadaabaaba", "aaba"), ("xyzzzyx", "zyx"),
        ("абракадабра", "бра"), ("🙂🙂🙂", "🙂🙂"),
        ("a" * 400 + "b", "a" * 15 + "b"),
    ]
    rng = random.Random(seed)
    for _ in range(600):
        alphabet = rng.choice(("ab", "abcde", "aabc", "ab🙂", "abcаб"))
        text = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 85)))
        pattern = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 12)))
        cases.append((text, pattern))
    for text, pattern in cases:
        expected = reference_occurrences(text, pattern)
        for name, search in ALGORITHMS:
            found, comparisons = search(text, pattern)
            assert found == expected, (name, text, pattern, found, expected)
            assert comparisons >= 0
    # Коллизии с маленьким модулем: совпадение хешей само по себе не вхождение.
    for text, pattern in cases:
        found, _ = rabin_karp_search(text, pattern, base=3, mod=7)
        assert found == reference_occurrences(text, pattern)
    assert naive_search("", "abc") == ([], 0)
    assert boyer_moore_search("aaaa", "aa")[0] == [0, 1, 2]
    print(f"self_check: OK ({len(cases)} наборов × 4 алгоритма; коллизии проверены)")


TEXT_SIZE = 100_000
PATTERN_LENGTHS = [4, 16, 64]
REPEATS = 5
LEXICON = [
    "data", "search", "pattern", "index", "hash", "log", "event",
    "system", "error", "server", "signal", "buffer", "stream",
    "packet", "record",
]


def make_small_alphabet_text(rng: random.Random, length: int) -> str:
    return "".join(rng.choice("ab") for _ in range(length))


def make_natural_text(rng: random.Random, length: int) -> str:
    words, total = [], 0
    while total < length:
        word = rng.choice(LEXICON)
        words.append(word)
        total += len(word) + 1
    return " ".join(words)[:length]


def plant_pattern(rng: random.Random, text: str, pattern: str, count: int) -> str:
    chars = list(text)
    for _ in range(count):
        pos = rng.randrange(0, len(chars) - len(pattern) + 1)
        chars[pos:pos + len(pattern)] = pattern
    return "".join(chars)


def bench(search, text: str, pattern: str, repeats: int = REPEATS) -> float:
    search(text, pattern)
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        search(text, pattern)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def draw_graphs(rows: list[dict], destination: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(13, 8), layout="constrained")
    types = ("small_alphabet", "natural_like")
    for row_i, text_type in enumerate(types):
        for col_i, field in enumerate(("comparisons", "time_seconds")):
            ax = axes[row_i][col_i]
            for algo, _ in ALGORITHMS:
                points = sorted(
                    (int(r["pattern_length"]), float(r[field]))
                    for r in rows
                    if r["text_type"] == text_type and r["algorithm"] == algo
                )
                ax.plot([p[0] for p in points], [p[1] for p in points],
                        marker="o", label=algo)
            ax.set_xlabel("Длина шаблона")
            ax.set_ylabel("Сравнения символов" if col_i == 0 else "Время, с")
            ax.set_title(("Малый алфавит (a,b)" if row_i == 0 else "Текст из слов")
                         + (" — сравнения" if col_i == 0 else " — время"))
            ax.grid(alpha=0.25)
            ax.legend(fontsize=8)
    fig.suptitle("ЛР №7. Сравнение поиска подстрок, вариант 2", fontsize=14)
    fig.savefig(destination.with_suffix(".png"), dpi=170)
    fig.savefig(destination.with_suffix(".svg"))
    plt.close(fig)


def run_benchmarks(seed: int, output_dir: Path, fast: bool = False) -> list[dict]:
    rng = random.Random(seed)
    text_size = 20_000 if fast else TEXT_SIZE
    suffix = "-fast" if fast else ""
    texts = {
        "small_alphabet": make_small_alphabet_text(rng, text_size),
        "natural_like": make_natural_text(rng, text_size),
    }
    rows = []
    for text_type, text in texts.items():
        for length in PATTERN_LENGTHS:
            start = rng.randrange(0, len(text) - length + 1)
            pattern = text[start:start + length]
            sample = plant_pattern(rng, text, pattern, 5)
            expected = reference_occurrences(sample, pattern)
            for name, search in ALGORITHMS:
                positions, comparisons = search(sample, pattern)
                assert positions == expected, (text_type, length, name)
                t = bench(search, sample, pattern)
                rows.append({
                    "variant": seed - 30, "seed": seed, "text_type": text_type,
                    "text_length": len(sample), "pattern_length": length,
                    "algorithm": name, "occurrences": len(positions),
                    "comparisons": comparisons, "time_seconds": f"{t:.8f}",
                })
                print(f"{text_type:15} m={length:2} {name:12} "
                      f"occ={len(positions):4} cmp={comparisons:8} t={t:.5f}s",
                      flush=True)
    out = output_dir / f"lab07-results-variant2{suffix}.csv"
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    draw_graphs(rows, output_dir / f"lab07-graphs-variant2{suffix}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", type=int, required=True)
    parser.add_argument("--fast", action="store_true")
    args = parser.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check(seed)
    run_benchmarks(seed, Path(__file__).resolve().parent, args.fast)


if __name__ == "__main__":
    main()
