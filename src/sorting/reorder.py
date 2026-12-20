"""Minimal plan of moves to reorder a playlist (keeps "added at" dates)."""

from bisect import bisect_left, insort
from collections import Counter, defaultdict, deque
from dataclasses import dataclass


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


@dataclass(frozen=True)
class Move:
    """One reorder call: move the item at range_start before insert_before."""

    range_start: int
    insert_before: int  # position in the order before the move


def apply_moves(items: list, moves: list[Move]) -> list:
    """Return items after applying the moves one by one, like Spotify does."""
    result = list(items)
    for move in moves:
        item = result.pop(move.range_start)
        target = move.insert_before
        result.insert(target if target < move.range_start else target - 1, item)
    return result


def plan_moves(current: list, target: list) -> list[Move]:
    """Fewest moves that turn current into target (same items, maybe duplicates).

    Items on a longest increasing subsequence stay; every other item is moved
    once, in target order, next to an item that is already in place.
    """
    if Counter(current) != Counter(target):
        raise ValueError("current and target must contain the same items")

    # Target position of each current item; duplicates matched in order
    free_positions = defaultdict(deque)
    for position, item in enumerate(target):
        free_positions[item].append(position)
    positions = [free_positions[item].popleft() for item in current]

    placed = sorted(positions[i] for i in longest_increasing_subsequence(positions))
    order = list(positions)  # target positions, in the playlist's current order
    moves = []
    for t in sorted(set(positions) - set(placed)):
        start = order.index(t)
        k = bisect_left(placed, t)
        if k < len(placed):  # put it right before the next placed item
            insert_before = order.index(placed[k])
        else:  # or right after the last one
            insert_before = order.index(placed[k - 1]) + 1
        move = Move(start, insert_before)
        order = apply_moves(order, [move])
        moves.append(move)
        insort(placed, t)
    return moves
