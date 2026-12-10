#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QuickSort with randomized pivot and three-way partitioning."""
from __future__ import annotations

import random


def quicksort(data: list[int]) -> list[int]:
    result = list(data)
    stack = [(0, len(result) - 1)]

    while stack:
        lo, hi = stack.pop()
        while lo < hi:
            pivot = result[random.randrange(lo, hi + 1)]
            lt, i, gt = lo, lo, hi

            while i <= gt:
                if result[i] < pivot:
                    result[lt], result[i] = result[i], result[lt]
                    lt += 1
                    i += 1
                elif result[i] > pivot:
                    result[i], result[gt] = result[gt], result[i]
                    gt -= 1
                else:
                    i += 1

            if lt - lo < hi - gt:
                if gt + 1 < hi:
                    stack.append((gt + 1, hi))
                hi = lt - 1
            else:
                if lo < lt - 1:
                    stack.append((lo, lt - 1))
                lo = gt + 1

    return result


if __name__ == "__main__":
    print(quicksort([5, 2, 9, 1, 7, 2, 2]))
