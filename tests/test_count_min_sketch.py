from ecommerce_stream.data_structures.count_min_sketch import CountMinSketch


def test_single_update_and_estimate():
    cms = CountMinSketch(width=100, depth=5)

    cms.update("iphone")
    assert cms.estimate("iphone") >= 1


def test_multiple_updates_accumulate():
    cms = CountMinSketch(width=100, depth=5)

    cms.update("iphone", 3)
    cms.update("iphone", 2)

    assert cms.estimate("iphone") >= 5


def test_bulk_update():
    cms = CountMinSketch(width=100, depth=5)

    cms.bulk_update(["iphone", "iphone", "galaxy"])

    assert cms.estimate("iphone") >= 2
    assert cms.estimate("galaxy") >= 1


def test_no_underestimation_for_positive_updates():
    cms = CountMinSketch(width=500, depth=5)

    exact = {
        "iphone": 10,
        "galaxy": 7,
        "charger": 3,
    }

    for key, count in exact.items():
        cms.update(key, count)

    for key, count in exact.items():
        assert cms.estimate(key) >= count


def test_total_count_tracks_updates():
    cms = CountMinSketch(width=100, depth=5)

    cms.update("iphone", 4)
    cms.update("galaxy", 6)

    assert cms.total_count == 10


def test_zero_count_update_does_nothing():
    cms = CountMinSketch(width=100, depth=5)

    cms.update("iphone", 0)

    assert cms.estimate("iphone") == 0
    assert cms.total_count == 0


def test_negative_count_raises_error():
    cms = CountMinSketch(width=100, depth=5)

    try:
        cms.update("iphone", -1)
        assert False, "expected ValueError for negative count"
    except ValueError:
        pass


def test_invalid_dimensions_raise_error():
    try:
        CountMinSketch(width=0, depth=5)
        assert False, "expected ValueError for width=0"
    except ValueError:
        pass

    try:
        CountMinSketch(width=100, depth=0)
        assert False, "expected ValueError for depth=0"
    except ValueError:
        pass