import itertools
import random
import pytest

from src.sorting.reorder import (
    Move,
    apply_moves,
    longest_increasing_subsequence,
    plan_moves,
)

# longest_increasing_subsequence


def is_increasing_run(seq, indices) -> bool:
    """True if indices go forward and pick strictly increasing values."""
    pairs = zip(indices, indices[1:])
    return all(i < j and seq[i] < seq[j] for i, j in pairs)


def brute_force_lis_length(seq) -> int:
    """Length of the longest increasing subsequence, by trying every subset."""
    for size in range(len(seq), 0, -1):
        for indices in itertools.combinations(range(len(seq)), size):
            if is_increasing_run(seq, list(indices)):
                return size
    return 0


def test_lis_example():
    assert longest_increasing_subsequence([2, 0, 1, 4, 3]) == [1, 2, 4]


def test_lis_edge_cases():
    assert not longest_increasing_subsequence([])
    assert longest_increasing_subsequence([5]) == [0]
    assert longest_increasing_subsequence([0, 1, 2]) == [0, 1, 2]
    assert len(longest_increasing_subsequence([3, 2, 1, 0])) == 1


def test_lis_matches_brute_force():
    rng = random.Random(0)
    for _ in range(500):
        seq = rng.sample(range(20), rng.randint(0, 8))
        result = longest_increasing_subsequence(seq)
        assert is_increasing_run(seq, result)
        assert len(result) == brute_force_lis_length(seq)


# apply_moves


def test_apply_moves_uses_positions_before_the_move():
    items = ["A", "B", "C", "D"]
    assert apply_moves(items, [Move(0, 3)]) == ["B", "C", "A", "D"]
    assert apply_moves(items, [Move(0, 4)]) == ["B", "C", "D", "A"]
    assert apply_moves(items, [Move(3, 0)]) == ["D", "A", "B", "C"]


# plan_moves


def test_plan_moves_example():
    current = ["A", "B", "C", "D", "E"]
    target = ["B", "C", "A", "E", "D"]
    moves = plan_moves(current, target)
    assert apply_moves(current, moves) == target
    assert len(moves) == 2


def test_plan_moves_with_nothing_to_do():
    assert not plan_moves(["A", "B", "C"], ["A", "B", "C"])
    assert not plan_moves([], [])


def test_plan_moves_handles_duplicates_and_nulls():
    current = ["A", "B", "A", None, "C"]
    target = ["A", "A", "C", "B", None]
    assert apply_moves(current, plan_moves(current, target)) == target


def test_plan_moves_rejects_different_items():
    with pytest.raises(ValueError):
        plan_moves(["A", "B"], ["A", "C"])
    with pytest.raises(ValueError):
        plan_moves(["A", "A"], ["A"])


def test_plan_moves_on_random_playlists():
    rng = random.Random(0)
    for _ in range(500):
        current = [f"u{rng.randint(0, 5)}" for _ in range(rng.randint(0, 12))]
        target = current[:]
        rng.shuffle(target)
        assert apply_moves(current, plan_moves(current, target)) == target


def test_plan_moves_is_minimal_without_duplicates():
    rng = random.Random(1)
    for _ in range(200):
        current = list(range(rng.randint(0, 10)))
        target = current[:]
        rng.shuffle(target)
        positions = [target.index(item) for item in current]
        expected = len(current) - len(longest_increasing_subsequence(positions))
        assert len(plan_moves(current, target)) == expected
