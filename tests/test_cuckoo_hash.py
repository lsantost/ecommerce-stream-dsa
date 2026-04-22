from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable


def test_put_and_get():
    table = CuckooHashTable()

    table.put("sku-1", "product-1")
    table.put("sku-2", "product-2")

    assert table.get("sku-1") == "product-1"
    assert table.get("sku-2") == "product-2"
    assert table.get("sku-3") is None


def test_update_existing_key():
    table = CuckooHashTable()

    table.put("sku-1", "product-1")
    table.put("sku-1", "product-1-updated")

    assert table.get("sku-1") == "product-1-updated"
    assert len(table) == 1


def test_contains():
    table = CuckooHashTable()

    table.put("sku-1", "product-1")

    assert table.contains("sku-1") is True
    assert table.contains("sku-99") is False


def test_delete_existing_key():
    table = CuckooHashTable()

    table.put("sku-1", "product-1")
    deleted = table.delete("sku-1")

    assert deleted is True
    assert table.get("sku-1") is None
    assert len(table) == 0


def test_delete_missing_key():
    table = CuckooHashTable()

    deleted = table.delete("missing")
    assert deleted is False


def test_rehash_preserves_entries():
    table = CuckooHashTable(initial_capacity=4, max_displacements=8)

    for i in range(50):
        table.put(f"key-{i}", f"value-{i}")

    for i in range(50):
        assert table.get(f"key-{i}") == f"value-{i}"

    assert len(table) == 50


def test_items_returns_all_entries():
    table = CuckooHashTable()

    inserted = {
        "a": 1,
        "b": 2,
        "c": 3,
    }

    for k, v in inserted.items():
        table.put(k, v)

    recovered = dict(table.items())
    assert recovered == inserted