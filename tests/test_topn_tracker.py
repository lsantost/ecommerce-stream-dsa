from ecommerce_stream.data_structures.count_min_sketch import CountMinSketch
from ecommerce_stream.domain.events import Event
from ecommerce_stream.domain.product import Product
from ecommerce_stream.services.topn_tracker import TopNTrackerService


def make_product(
    product_id: str,
    sku: str,
    name: str,
    category: str,
    brand: str = "Generic",
    price: float = 100.0,
) -> Product:
    return Product(
        product_id=product_id,
        sku=sku,
        name=name,
        category=category,
        brand=brand,
        price=price,
    )


def make_purchase_event(
    event_id: str,
    product_id: str,
    category: str | None = None,
) -> Event:
    return Event(
        event_id=event_id,
        timestamp_ms=1000,
        event_type="purchase",
        user_id="user-1",
        session_id="session-1",
        product_id=product_id,
        sku=None,
        product_name=None,
        category=category,
        query_text=None,
        card_hash=None,
        ip_hash=None,
        order_type="standard",
        amount=100.0,
        review_score=None,
        purchase_status="success",
    )


def test_single_purchase_updates_topn():
    tracker = TopNTrackerService(n=3)

    tracker.register_product(make_product("p1", "SKU-001", "iPhone 15", "Electronics"))
    tracker.process_event(make_purchase_event("evt-1", "p1"))

    result = tracker.get_topn("Electronics")

    assert result == [(1, "p1")]


def test_multiple_purchases_rank_products_correctly():
    tracker = TopNTrackerService(n=3)

    tracker.register_product(make_product("p1", "SKU-001", "iPhone 15", "Electronics"))
    tracker.register_product(make_product("p2", "SKU-002", "Galaxy S24", "Electronics"))
    tracker.register_product(make_product("p3", "SKU-003", "Pixel 8", "Electronics"))

    tracker.process_event(make_purchase_event("evt-1", "p1"))
    tracker.process_event(make_purchase_event("evt-2", "p2"))
    tracker.process_event(make_purchase_event("evt-3", "p2"))
    tracker.process_event(make_purchase_event("evt-4", "p3"))
    tracker.process_event(make_purchase_event("evt-5", "p3"))
    tracker.process_event(make_purchase_event("evt-6", "p3"))

    result = tracker.get_topn("Electronics")

    assert result == [
        (3, "p3"),
        (2, "p2"),
        (1, "p1"),
    ]


def test_only_purchase_events_affect_topn():
    tracker = TopNTrackerService(n=3)
    tracker.register_product(make_product("p1", "SKU-001", "iPhone 15", "Electronics"))

    non_purchase = Event(
        event_id="evt-1",
        timestamp_ms=1000,
        event_type="view",
        user_id="user-1",
        session_id="session-1",
        product_id="p1",
        category="Electronics",
    )

    tracker.process_event(non_purchase)

    assert tracker.get_topn("Electronics") == []


def test_topn_limit_is_enforced():
    tracker = TopNTrackerService(n=2)

    tracker.register_product(make_product("p1", "SKU-001", "A", "Electronics"))
    tracker.register_product(make_product("p2", "SKU-002", "B", "Electronics"))
    tracker.register_product(make_product("p3", "SKU-003", "C", "Electronics"))

    tracker.process_event(make_purchase_event("evt-1", "p1"))
    tracker.process_event(make_purchase_event("evt-2", "p2"))
    tracker.process_event(make_purchase_event("evt-3", "p2"))
    tracker.process_event(make_purchase_event("evt-4", "p3"))
    tracker.process_event(make_purchase_event("evt-5", "p3"))
    tracker.process_event(make_purchase_event("evt-6", "p3"))

    result = tracker.get_topn("Electronics")

    assert result == [
        (3, "p3"),
        (2, "p2"),
    ]


def test_exact_count_is_tracked():
    tracker = TopNTrackerService(n=3)
    tracker.register_product(make_product("p1", "SKU-001", "A", "Electronics"))

    tracker.process_event(make_purchase_event("evt-1", "p1"))
    tracker.process_event(make_purchase_event("evt-2", "p1"))
    tracker.process_event(make_purchase_event("evt-3", "p1"))

    assert tracker.get_exact_count("Electronics", "p1") == 3


def test_cms_updates_in_parallel():
    cms = CountMinSketch(width=200, depth=5)
    tracker = TopNTrackerService(n=3, cms=cms)

    tracker.register_product(make_product("p1", "SKU-001", "A", "Electronics"))

    tracker.process_event(make_purchase_event("evt-1", "p1"))
    tracker.process_event(make_purchase_event("evt-2", "p1"))

    exact = tracker.get_exact_count("Electronics", "p1")
    estimated = tracker.get_estimated_count("Electronics", "p1")

    assert exact == 2
    assert estimated is not None
    assert estimated >= exact


def test_event_category_fallbacks_to_registered_product_category():
    tracker = TopNTrackerService(n=3)
    tracker.register_product(make_product("p1", "SKU-001", "A", "Electronics"))

    tracker.process_event(make_purchase_event("evt-1", "p1", category=None))

    assert tracker.get_topn("Electronics") == [(1, "p1")]