"""Build two sets of ids, run the set operations, and compare the memory with a Python set."""
import sys

from roaring import BitmapSet

dense = BitmapSet(range(0, 50000))                    # one dense container
sparse = BitmapSet(range(0, 50000, 500))              # 100 values, one sparse container
wide = BitmapSet(range(0, 500000, 1000))              # values spread over 8 containers

for name, values in (("dense 0..49999", dense), ("every 500th", sparse), ("wide stride", wide)):
    python_set = set(values)
    print(f"{name}: {len(values)} values, containers {values.containers()}")
    print(f"  container payload: {values.memory_bytes():6d} bytes")
    print(f"  a Python set of the same ints: {sys.getsizeof(python_set) + sum(sys.getsizeof(v) for v in python_set):6d} bytes")

print()
left = BitmapSet(range(0, 20000))
right = BitmapSet(range(10000, 30000))
union = left.union(right)
intersection = left.intersection(right)
difference = left.difference(right)
print(f"left {len(left)}, right {len(right)}")
print(f"  union {len(union)}, intersection {len(intersection)}, difference {len(difference)}")
print(f"  union containers: {union.containers()}")
print(f"  sample of the intersection: {intersection.to_list()[:3]} ... {intersection.to_list()[-3:]}")
print(f"  membership checks: 15000 in union {15000 in union}, 25000 in union {25000 in union}, "
      f"25000 in difference {25000 in difference}")

print()
small = BitmapSet([1, 2, 3, 70000])
small.discard(2)
print(f"after discarding 2: {small.to_list()}, containers {small.containers()}")
