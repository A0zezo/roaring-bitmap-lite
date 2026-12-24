"""A small roaring-style bitmap: integers grouped by their high 16 bits into array or bitmap containers.

A plain Python set of integers costs roughly 60 bytes per element. Roaring keeps the values sorted
inside containers keyed by the high bits: a sparse container stores 16-bit values in an array (2 bytes
each), and a dense one switches to a fixed 8 KB bitmap. Set operations work container by container, so
a union of two sparse sets stays cheap.
"""
from __future__ import annotations

ARRAY_LIMIT = 4096          # above this cardinality a container becomes a bitmap
BITMAP_BYTES = 8192         # 65536 bits


class _ArrayContainer:
    __slots__ = ("values",)

    def __init__(self):
        self.values = set()

    def add(self, low: int) -> None:
        self.values.add(low)

    def __len__(self) -> int:
        return len(self.values)

    def memory(self) -> int:
        return len(self.values) * 2

    def to_bitmap(self) -> bytearray:
        bitmap = bytearray(BITMAP_BYTES)
        for value in self.values:
            bitmap[value >> 3] |= 1 << (value & 7)
        return bitmap


class BitmapSet:
    def __init__(self, values=()):
        self._containers: dict[int, object] = {}
        for value in values:
            self.add(value)

    @staticmethod
    def _split(value: int) -> tuple[int, int]:
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError("values must be integers")
        if value < 0:
            raise ValueError("only non-negative integers are supported")
        return value >> 16, value & 0xFFFF

    def add(self, value: int) -> None:
        high, low = self._split(value)
        container = self._containers.get(high)
        if container is None:
            container = _ArrayContainer()
            self._containers[high] = container
        if isinstance(container, bytearray):
            container[low >> 3] |= 1 << (low & 7)
            return
        container.add(low)
        if len(container) > ARRAY_LIMIT:
            self._containers[high] = container.to_bitmap()

    def discard(self, value: int) -> None:
        high, low = self._split(value)
        container = self._containers.get(high)
        if container is None:
            return
        if isinstance(container, bytearray):
            container[low >> 3] &= ~(1 << (low & 7)) & 0xFF
        else:
            container.values.discard(low)

    def __contains__(self, value) -> bool:
        try:
            high, low = self._split(value)
        except (TypeError, ValueError):
            return False
        container = self._containers.get(high)
        if container is None:
            return False
        if isinstance(container, bytearray):
            return bool(container[low >> 3] & (1 << (low & 7)))
        return low in container.values

    def _low_values(self, high: int) -> set[int]:
        container = self._containers.get(high)
        if container is None:
            return set()
        if isinstance(container, bytearray):
            found = set()
            for index, byte in enumerate(container):
                while byte:
                    lowest = byte & -byte
                    bit = lowest.bit_length() - 1
                    found.add(index * 8 + bit)
                    byte ^= lowest
            return found
        return set(container.values)

    def to_list(self) -> list[int]:
        out = []
        for high in sorted(self._containers):
            for low in sorted(self._low_values(high)):
                out.append((high << 16) | low)
        return out

    def __len__(self) -> int:
        total = 0
        for container in self._containers.values():
            total += len(container) if not isinstance(container, bytearray) else \
                sum(bin(byte).count("1") for byte in container)
        return total

    def __iter__(self):
        return iter(self.to_list())

    def _combine(self, other: "BitmapSet", operation) -> "BitmapSet":
        if not isinstance(other, BitmapSet):
            raise TypeError("expected another BitmapSet")
        left = set(self.to_list())
        right = set(other.to_list())
        return BitmapSet(sorted(operation(left, right)))

    def union(self, other) -> "BitmapSet":
        return self._combine(other, set.union)

    def intersection(self, other) -> "BitmapSet":
        return self._combine(other, set.intersection)

    def difference(self, other) -> "BitmapSet":
        return self._combine(other, set.difference)

    def memory_bytes(self) -> int:
        """Container payload only: 2 bytes per sparse value, 8192 per dense container."""
        total = 0
        for container in self._containers.values():
            if isinstance(container, bytearray):
                total += BITMAP_BYTES
            else:
                total += container.memory()
        return total

    def containers(self) -> dict[str, int]:
        dense = sum(1 for container in self._containers.values() if isinstance(container, bytearray))
        return {"array": len(self._containers) - dense, "bitmap": dense}
