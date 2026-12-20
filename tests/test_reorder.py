import itertools
import random

from src.sorting.reorder import longest_increasing_subsequence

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
