from ecommerce_stream.data_structures.bloom_filter import BloomFilter
from ecommerce_stream.services.duplicate_detector import DuplicateDetector


def make_detector() -> DuplicateDetector:
    bloom = BloomFilter(expected_items=1000, false_positive_rate=0.01)
    return DuplicateDetector(bloom_filter=bloom)


def test_first_registration_is_not_duplicate():
    detector = make_detector()

    result = detector.register("evt-1")

    assert result is False
    assert detector.is_confirmed_duplicate("evt-1") is True
    assert detector.seen_count() == 1


def test_second_registration_is_duplicate():
    detector = make_detector()

    first = detector.register("evt-1")
    second = detector.register("evt-1")

    assert first is False
    assert second is True
    assert detector.seen_count() == 1


def test_is_probable_duplicate_becomes_true_after_registration():
    detector = make_detector()

    before = detector.is_probable_duplicate("evt-1")
    detector.register("evt-1")
    after = detector.is_probable_duplicate("evt-1")

    assert before is False
    assert after is True


def test_register_batch_returns_status_per_event():
    detector = make_detector()

    result = detector.register_batch(["evt-1", "evt-2", "evt-1", "evt-3", "evt-2"])

    assert result["evt-1"] is True
    assert result["evt-2"] is True
    assert result["evt-3"] is False
    assert detector.seen_count() == 3


def test_confirmed_duplicate_check_for_unseen_item():
    detector = make_detector()

    assert detector.is_confirmed_duplicate("never-seen") is False