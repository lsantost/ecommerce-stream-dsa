from ecommerce_stream.data_structures.bloom_filter import BloomFilter
from ecommerce_stream.data_structures.count_min_sketch import CountMinSketch
from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable
from ecommerce_stream.data_structures.priority_queue import OrderPriorityQueue
from ecommerce_stream.data_structures.trie import WeightedTrie
from ecommerce_stream.domain.events import Event
from ecommerce_stream.domain.product import Product
from ecommerce_stream.indexes.product_catalog import ProductCatalog
from ecommerce_stream.services.autocomplete_service import AutocompleteService
from ecommerce_stream.services.duplicate_detector import DuplicateDetector
from ecommerce_stream.services.fraud_detection import FraudDetectionService
from ecommerce_stream.services.metrics_service import MetricsService
from ecommerce_stream.services.order_processing import OrderProcessingService
from ecommerce_stream.services.stream_router import StreamRouter
from ecommerce_stream.services.topn_tracker import TopNTrackerService


def make_catalog() -> ProductCatalog:
    return ProductCatalog(
        sku_index=CuckooHashTable(),
        name_index=CuckooHashTable(),
        category_index=CuckooHashTable(),
    )


def make_product(
    product_id: str = "p1",
    sku: str = "SKU-001",
    name: str = "iPhone 15",
    category: str = "Electronics",
) -> Product:
    return Product(
        product_id=product_id,
        sku=sku,
        name=name,
        category=category,
        brand="Generic",
        price=100.0,
    )


def make_purchase_event(
    event_id: str,
    product_id: str = "p1",
    category: str = "Electronics",
    order_type: str = "standard",
    card_hash: str = "card-1",
    user_id: str = "user-1",
    ip_hash: str = "ip-1",
) -> Event:
    return Event(
        event_id=event_id,
        timestamp_ms=1000,
        event_type="purchase",
        user_id=user_id,
        session_id="session-1",
        product_id=product_id,
        sku="SKU-001",
        product_name="iPhone 15",
        category=category,
        query_text=None,
        card_hash=card_hash,
        ip_hash=ip_hash,
        order_type=order_type,
        amount=100.0,
        review_score=None,
        purchase_status="success",
    )


def build_router() -> tuple[StreamRouter, MetricsService, OrderProcessingService, FraudDetectionService, TopNTrackerService, AutocompleteService]:
    catalog = make_catalog()
    product = make_product()
    catalog.add_product(product)

    trie = WeightedTrie(k=5)
    autocomplete_service = AutocompleteService(trie=trie, catalog=catalog)
    autocomplete_service.register_product(product, initial_score=0)

    topn_service = TopNTrackerService(n=3, cms=CountMinSketch(width=200, depth=5))
    topn_service.register_product(product)

    router = StreamRouter(
        duplicate_detector=DuplicateDetector(BloomFilter(expected_items=1000, false_positive_rate=0.01)),
        order_service=OrderProcessingService(OrderPriorityQueue()),
        fraud_service=FraudDetectionService(),
        topn_service=topn_service,
        autocomplete_service=autocomplete_service,
        metrics_service=MetricsService(),
    )

    return (
        router,
        router.metrics,
        router.order_service,
        router.fraud_service,
        router.topn_service,
        router.autocomplete_service,
    )


def test_process_non_duplicate_purchase_updates_all_relevant_services():
    router, metrics, order_service, fraud_service, topn_service, autocomplete_service = build_router()

    event = make_purchase_event("evt-1")
    result = router.process_event(event)

    assert result["duplicate"] is False
    assert result["order_created"] is not None
    assert result["alert"] is None

    assert metrics.get_count("events_total") == 1
    assert metrics.get_count("event_type::purchase") == 1

    assert order_service.pending_count() == 1
    assert topn_service.get_exact_count("Electronics", "p1") == 1
    assert autocomplete_service.get_score("p1") == 100
    assert len(fraud_service.alerts) == 0


def test_duplicate_event_is_blocked_from_downstream_processing():
    router, metrics, order_service, fraud_service, topn_service, autocomplete_service = build_router()

    event = make_purchase_event("evt-1")

    first = router.process_event(event)
    second = router.process_event(event)

    assert first["duplicate"] is False
    assert second["duplicate"] is True

    assert metrics.get_count("events_total") == 2
    assert metrics.get_count("duplicates_detected") == 1

    # Should only process once downstream
    assert order_service.pending_count() == 1
    assert topn_service.get_exact_count("Electronics", "p1") == 1
    assert autocomplete_service.get_score("p1") == 100
    assert len(fraud_service.alerts) == 0


def test_router_propagates_fraud_alert():
    router, metrics, order_service, fraud_service, topn_service, autocomplete_service = build_router()

    router.process_event(make_purchase_event("evt-1", card_hash="card-1", user_id="u1", ip_hash="ip-1"))
    router.process_event(make_purchase_event("evt-2", card_hash="card-1", user_id="u2", ip_hash="ip-1"))
    result = router.process_event(make_purchase_event("evt-3", card_hash="card-1", user_id="u3", ip_hash="ip-1"))

    assert result["duplicate"] is False
    assert result["alert"] is not None
    assert metrics.get_count("fraud_alerts") == 1
    assert len(fraud_service.alerts) == 1


def test_non_purchase_event_still_counts_but_does_not_create_order():
    router, metrics, order_service, fraud_service, topn_service, autocomplete_service = build_router()

    event = Event(
        event_id="evt-view-1",
        timestamp_ms=1000,
        event_type="view",
        user_id="user-1",
        session_id="session-1",
        product_id="p1",
        sku="SKU-001",
        product_name="iPhone 15",
        category="Electronics",
    )

    result = router.process_event(event)

    assert result["duplicate"] is False
    assert result["order_created"] is None
    assert metrics.get_count("events_total") == 1
    assert metrics.get_count("event_type::view") == 1

    assert order_service.pending_count() == 0
    assert topn_service.get_exact_count("Electronics", "p1") == 0
    assert autocomplete_service.get_score("p1") == 2