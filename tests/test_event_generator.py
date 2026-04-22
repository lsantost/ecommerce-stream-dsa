from pathlib import Path

from ecommerce_stream.domain.product import Product
from ecommerce_stream.stream.event_generator import EventGenerator
from ecommerce_stream.stream.parser import parse_events_csv


def make_products() -> list[Product]:
    return [
        Product("p1", "SKU-001", "iPhone 15", "Electronics", "Apple", 999.0),
        Product("p2", "SKU-002", "Galaxy S24", "Electronics", "Samsung", 899.0),
        Product("p3", "SKU-003", "Office Chair", "Furniture", "ErgoHome", 199.0),
    ]


def test_generate_events_returns_requested_count():
    generator = EventGenerator(seed=42)
    events = generator.generate_events(
        products=make_products(),
        num_events=100,
        duplicate_rate=0.0,
        fraud_rate=0.0,
    )

    assert len(events) == 100


def test_generated_events_have_required_core_fields():
    generator = EventGenerator(seed=42)
    events = generator.generate_events(
        products=make_products(),
        num_events=50,
        duplicate_rate=0.0,
        fraud_rate=0.0,
    )

    for event in events:
        assert event.event_id
        assert event.timestamp_ms > 0
        assert event.event_type
        assert event.user_id
        assert event.session_id


def test_generate_events_includes_purchase_related_fields_when_needed():
    generator = EventGenerator(seed=42)
    events = generator.generate_events(
        products=make_products(),
        num_events=500,
        duplicate_rate=0.0,
        fraud_rate=0.0,
    )

    purchases = [e for e in events if e.event_type == "purchase"]
    assert purchases, "Expected at least one purchase event"

    for event in purchases:
        assert event.card_hash is not None
        assert event.ip_hash is not None
        assert event.order_type is not None
        assert event.amount is not None


def test_write_and_parse_roundtrip(tmp_path: Path):
    generator = EventGenerator(seed=42)
    events = generator.generate_events(
        products=make_products(),
        num_events=50,
        duplicate_rate=0.0,
        fraud_rate=0.0,
    )

    output_path = tmp_path / "generated_events.csv"
    generator.write_events_csv(output_path, events)

    parsed = list(parse_events_csv(output_path))

    assert len(parsed) == 50
    assert parsed[0].event_id == events[0].event_id


def test_duplicate_rate_can_create_repeated_event_ids():
    generator = EventGenerator(seed=42)
    events = generator.generate_events(
        products=make_products(),
        num_events=500,
        duplicate_rate=0.1,
        fraud_rate=0.0,
    )

    event_ids = [e.event_id for e in events]
    assert len(set(event_ids)) < len(event_ids)


def test_fraud_rate_can_create_suspicious_card_patterns():
    generator = EventGenerator(seed=42)
    events = generator.generate_events(
        products=make_products(),
        num_events=500,
        duplicate_rate=0.0,
        fraud_rate=0.05,
    )

    fraud_like = [e for e in events if e.card_hash and e.card_hash.startswith("fraud-card-")]
    assert len(fraud_like) > 0