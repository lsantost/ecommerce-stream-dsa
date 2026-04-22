from __future__ import annotations

from typing import Generic, TypeVar

from ecommerce_stream.utils.hashing import stable_hash

K = TypeVar("K")
V = TypeVar("V")


class CuckooHashTable(Generic[K, V]):
    """
    Cuckoo Hash Table using two hash functions and two tables.

    Design goals:
    - expected O(1) lookup
    - explicit rehash on insertion cycles
    - simple and readable implementation for academic projects
    """

    def __init__(
        self,
        initial_capacity: int = 16,
        max_displacements: int = 32,
        load_factor_threshold: float = 0.5,
    ) -> None:
        if initial_capacity < 4:
            initial_capacity = 4

        self.capacity = self._next_power_of_two(initial_capacity)
        self.max_displacements = max_displacements
        self.load_factor_threshold = load_factor_threshold

        self.table1: list[tuple[K, V] | None] = [None] * self.capacity
        self.table2: list[tuple[K, V] | None] = [None] * self.capacity
        self.size = 0

    def put(self, key: K, value: V) -> None:
        """
        Insert or update a key-value pair.
        """
        if self._update_if_exists(key, value):
            return

        if (self.size + 1) / (2 * self.capacity) > self.load_factor_threshold:
            self._rehash(self.capacity * 2)

        self._insert_with_displacement(key, value)

    def get(self, key: K) -> V | None:
        """
        Return the value associated with key, or None if not found.
        """
        idx1 = self._hash1(key)
        entry1 = self.table1[idx1]
        if entry1 is not None and entry1[0] == key:
            return entry1[1]

        idx2 = self._hash2(key)
        entry2 = self.table2[idx2]
        if entry2 is not None and entry2[0] == key:
            return entry2[1]

        return None

    def contains(self, key: K) -> bool:
        return self.get(key) is not None

    def delete(self, key: K) -> bool:
        """
        Delete key if present. Returns True if deleted, False otherwise.
        """
        idx1 = self._hash1(key)
        entry1 = self.table1[idx1]
        if entry1 is not None and entry1[0] == key:
            self.table1[idx1] = None
            self.size -= 1
            return True

        idx2 = self._hash2(key)
        entry2 = self.table2[idx2]
        if entry2 is not None and entry2[0] == key:
            self.table2[idx2] = None
            self.size -= 1
            return True

        return False

    def items(self) -> list[tuple[K, V]]:
        """
        Return all stored key-value pairs.
        """
        result: list[tuple[K, V]] = []
        for entry in self.table1:
            if entry is not None:
                result.append(entry)
        for entry in self.table2:
            if entry is not None:
                result.append(entry)
        return result

    def __len__(self) -> int:
        return self.size

    def __repr__(self) -> str:
        return f"CuckooHashTable(size={self.size}, capacity={self.capacity})"

    # -------------------------
    # Internal helpers
    # -------------------------

    def _insert_with_displacement(self, key: K, value: V) -> None:
        current: tuple[K, V] | None = (key, value)
        table_num = 1

        for _ in range(self.max_displacements):
            if current is None:
                self.size += 1
                return

            if table_num == 1:
                idx = self._hash1(current[0])
                current, self.table1[idx] = self.table1[idx], current
                table_num = 2
            else:
                idx = self._hash2(current[0])
                current, self.table2[idx] = self.table2[idx], current
                table_num = 1

        old_items = self.items()
        if current is not None:
            old_items.append(current)

        self._rehash(self.capacity * 2, old_items)

    def _update_if_exists(self, key: K, value: V) -> bool:
        idx1 = self._hash1(key)
        entry1 = self.table1[idx1]
        if entry1 is not None and entry1[0] == key:
            self.table1[idx1] = (key, value)
            return True

        idx2 = self._hash2(key)
        entry2 = self.table2[idx2]
        if entry2 is not None and entry2[0] == key:
            self.table2[idx2] = (key, value)
            return True

        return False

    def _rehash(self, new_capacity: int, entries: list[tuple[K, V]] | None = None) -> None:
        old_entries = entries if entries is not None else self.items()

        self.capacity = self._next_power_of_two(new_capacity)
        self.table1 = [None] * self.capacity
        self.table2 = [None] * self.capacity
        self.size = 0

        for key, value in old_entries:
            self._insert_rehash_safe(key, value)

    def _insert_rehash_safe(self, key: K, value: V) -> None:
        """
        Internal insert used only during rehash.
        If cycles persist, rehash again with larger capacity.
        """
        current: tuple[K, V] | None = (key, value)
        table_num = 1

        for _ in range(self.max_displacements * 2):
            if current is None:
                self.size += 1
                return

            if table_num == 1:
                idx = self._hash1(current[0])
                current, self.table1[idx] = self.table1[idx], current
                table_num = 2
            else:
                idx = self._hash2(current[0])
                current, self.table2[idx] = self.table2[idx], current
                table_num = 1

        all_entries = self.items()
        if current is not None:
            all_entries.append(current)
        self._rehash(self.capacity * 2, all_entries)

    def _hash1(self, key: K) -> int:
        return stable_hash(str(key), seed=1) % self.capacity

    def _hash2(self, key: K) -> int:
        return stable_hash(str(key), seed=2) % self.capacity

    @staticmethod
    def _next_power_of_two(n: int) -> int:
        power = 1
        while power < n:
            power <<= 1
        return power