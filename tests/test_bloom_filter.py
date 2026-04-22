from ecommerce_stream.data_structures.bloom_filter import BloomFilter


def test_inserted_items_are_found():
    bf = BloomFilter(expected_items=1000, false_positive_rate=0.01)

    items = ["evt-1", "evt-2", "evt-3", "evt-4"]
    for item in items:
        bf.add(item)

    for item in items:
        assert bf.might_contain(item) is True


def test_empty_filter_returns_false_for_unseen_item():
    bf = BloomFilter(expected_items=1000, false_positive_rate=0.01)

    assert bf.might_contain("never-seen") is False


def test_no_false_negatives_for_inserted_items():
    bf = BloomFilter(expected_items=500, false_positive_rate=0.01)

    inserted = [f"item-{i}" for i in range(200)]
    for item in inserted:
        bf.add(item)

    missing = [item for item in inserted if not bf.might_contain(item)]
    assert missing == []


def test_bit_array_size_is_positive():
    bf = BloomFilter(expected_items=1000, false_positive_rate=0.01)

    assert bf.bit_array_size_bytes() > 0
    assert bf.num_bits > 0
    assert bf.num_hashes > 0


def test_invalid_arguments_raise_error():
    try:
        BloomFilter(expected_items=0, false_positive_rate=0.01)
        assert False, "expected ValueError for expected_items=0"
    except ValueError:
        pass

    try:
        BloomFilter(expected_items=100, false_positive_rate=0)
        assert False, "expected ValueError for false_positive_rate=0"
    except ValueError:
        pass

    try:
        BloomFilter(expected_items=100, false_positive_rate=1)
        assert False, "expected ValueError for false_positive_rate=1"
    except ValueError:
        pass


def test_empirical_false_positive_rate_is_reasonable():
    bf = BloomFilter(expected_items=1000, false_positive_rate=0.01)

    inserted = [f"seen-{i}" for i in range(1000)]
    unseen = [f"unseen-{i}" for i in range(1000)]

    for item in inserted:
        bf.add(item)

    false_positives = sum(1 for item in unseen if bf.might_contain(item))
    empirical_fp_rate = false_positives / len(unseen)

    # Keep the threshold loose enough to avoid flaky tests
    assert empirical_fp_rate < 0.05