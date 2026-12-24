import random

import pytest

from roaring import BitmapSet


def test_add_and_contains():
    values = BitmapSet([1, 2, 70000])
    assert 1 in values and 70000 in values
    assert 3 not in values
    assert len(values) == 3
    assert values.to_list() == [1, 2, 70000]


def test_discard():
    values = BitmapSet(range(10))
    values.discard(5)
    values.discard(999)
    assert 5 not in values
    assert len(values) == 9


def test_duplicates_collapse():
    assert BitmapSet([4, 4, 4, 4]).to_list() == [4]


def test_set_operations_match_python_sets():
    rng = random.Random(7)
    left = {rng.randrange(0, 200000) for _ in range(500)}
    right = {rng.randrange(0, 200000) for _ in range(500)}
    a, b = BitmapSet(sorted(left)), BitmapSet(sorted(right))
    assert set(a.union(b).to_list()) == left | right
    assert set(a.intersection(b).to_list()) == left & right
    assert set(a.difference(b).to_list()) == left - right


def test_dense_container_switches_to_bitmap():
    values = BitmapSet(range(5000))
    assert values.containers() == {"array": 0, "bitmap": 1}
    assert len(values) == 5000
    assert 4999 in values and 5000 not in values
    assert values.memory_bytes() == 8192


def test_sparse_stays_an_array():
    values = BitmapSet(range(0, 100, 10))
    assert values.containers() == {"array": 1, "bitmap": 0}
    assert values.memory_bytes() == 20


def test_dense_range_is_cheaper_than_a_python_set():
    values = BitmapSet(range(40000))
    assert values.memory_bytes() < 40000 * 60 / 10      # a fraction of a Python set of ints
    assert len(values) == 40000


def test_high_values_use_separate_containers():
    values = BitmapSet([1, 65536, 65537, 200000])
    assert values.containers() == {"array": 3, "bitmap": 0}
    assert values.to_list() == [1, 65536, 65537, 200000]


def test_validation():
    with pytest.raises(ValueError):
        BitmapSet([-1])
    with pytest.raises(TypeError):
        BitmapSet([1.5])
    assert -1 not in BitmapSet([1])
    with pytest.raises(TypeError):
        BitmapSet([1]).union({1, 2})
