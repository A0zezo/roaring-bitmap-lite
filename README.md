# roaring-bitmap-lite

A small roaring-style bitmap: integers grouped by their high 16 bits, each group stored as either a sorted array or a fixed 8 KB bitmap depending on how dense it is. The demo compares the payload with what the same integers cost as a Python set.

## Layout

```
roaring/bitmap.py     BitmapSet
tests/test_bitmap.py  9 tests
demo.py               the run below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
dense 0..49999: 50000 values, containers {'array': 0, 'bitmap': 1}
  container payload:   8192 bytes
  a Python set of the same ints: 3497364 bytes
every 500th: 100 values, containers {'array': 1, 'bitmap': 0}
  container payload:    200 bytes
  a Python set of the same ints:  11204 bytes
wide stride: 500 values, containers {'array': 8, 'bitmap': 0}
  container payload:   1000 bytes
  a Python set of the same ints:  46980 bytes

left 20000, right 20000
  union 30000, intersection 10000, difference 10000
  union containers: {'array': 0, 'bitmap': 1}
  sample of the intersection: [10000, 10001, 10002] ... [19997, 19998, 19999]
  membership checks: 15000 in union True, 25000 in union True, 25000 in difference False

after discarding 2: [1, 3, 70000], containers {'array': 2, 'bitmap': 0}
```

`python -m pytest -q`:

```
.........                                                                [100%]
9 passed in 0.02s
```

## What the numbers say

- 50,000 consecutive ids: one bitmap container, 8192 bytes of payload against 3,497,364 bytes for a Python set of the same integers.
- 100 values every 500th id: 200 bytes against 11,204.
- 500 values spread over 8 containers: 1000 bytes against 46,980.
- Union, intersection and difference of two overlapping 20,000-value ranges give 30,000, 10,000 and 10,000, and membership checks agree with a Python set in the tests, including on 500 random values per side.

## Limits

- Non-negative integers only, and values are 16-bit split, so anything above 2^32 would need another level of containers.
- `memory_bytes` counts container payload only. The dict of containers and Python object overhead are not included, so the real total is higher, just not 60 bytes per value higher.
- Union, intersection and difference currently convert both sides to Python sets, which throws the memory advantage away during the operation. Doing it container by container is the obvious next step and is not done.
- A dense container is a flat 8 KB even at 4097 values, so the crossover point is a tradeoff rather than a win.
- No serialisation, no rank or select, and no run-length container.
