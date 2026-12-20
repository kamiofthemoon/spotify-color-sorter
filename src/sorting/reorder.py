"""Minimal plan of moves to reorder a playlist (keeps "added at" dates)."""

from bisect import bisect_left


def longest_increasing_subsequence(seq: list[int]) -> list[int]:
    """Indices of a longest strictly increasing subsequence of seq (O(n log n))."""
    tails = []  # tails[k]: index where the best run of length k + 1 ends
    tail_values = []  # seq[tails[k]], sorted, for binary search
    previous = [-1] * len(seq)  # index before i in its run, -1 if none

    for i, value in enumerate(seq):
        k = bisect_left(tail_values, value)
        if k > 0:
            previous[i] = tails[k - 1]
        if k == len(tails):
            tails.append(i)
            tail_values.append(value)
        else:
            tails[k] = i
            tail_values[k] = value

    result = []
    i = tails[-1] if tails else -1
    while i != -1:
        result.append(i)
        i = previous[i]
    return result[::-1]
