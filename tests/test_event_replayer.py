from pathlib import Path

from ecommerce_stream.data_structures.bloom_filter import BloomFilter
from ecommerce_stream.data_structures.count_min_sketch import CountMinSketch
from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable
from ecommerce_stream.data_structures.priority_queue import OrderPriorityQueue
from ecommerce_stream.data_structures.trie import WeightedTrie
from ecommerce_stream.domain.product import Product
from ecommerce_stream.indexes.product_catalog import ProductCatalog
from ecommerce_stream.services.autocomplete_service import AutocompleteService
from ecommerce_stream.services.duplicate_detector import DuplicateDetector
from ecommerce_stream.services.fraud_detection import FraudDetectionService
from ecommerce_stream.services.metrics_service import MetricsService
from ecommerce_stream.services.order_processing import OrderProcessingService
from ecommerce_stream.services.stream_router import StreamRouter
from ecommerce_stream.services.topn_tracker import TopNTrackerService
from ecommerce_stream.stream.event_replayer import EventReplayer
from ecommerce_stream.stream.parser import parse_events_csv


def make_catalog() -> ProductCatalog:
    return ProductCatalog(
        sku_index=CuckooHashTable(),
        name_index=CuckooHashTable(),
        category_index=CuckooHashTable(),
    )


def make_product() -> Product:
    return Product(
        product_id="p1",
        sku="SKU-001",
        name="iPhone 15",
        category="Electronics",
        brand="Generic",
        price=100.0,
    )


def build_router() -> tuple[StreamRouter, MetricsService, OrderProcessingService, TopNTrackerService, AutocompleteService]:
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
        router.topn_service,
        router.autocomplete_service,
    )


def test_parse_events_csv_and_replay(tmp_path: Path):
    csv_content = """event_id,timestamp_ms,event_type,user_id,session_id,product_id,sku,product_name,category,query_text,card_hash,ip_hash,order_type,amount,review_score,purchase_status
evt-1,1000,purchase,user-1,session-1,p1,SKU-001,iPhone 15,Electronics,,card-1,ip-1,express,100.0,,success
evt-2,1001,view,user-1,session-1,p1,SKU-001,iPhone 15,Electronics,,,,,,
evt-3,1002,purchase,user-2,session-2,p1,SKU-001,iPhone 15,Electronics,,card-2,ip-2,standard,100.0,,success
"""
    file_path = tmp_path / "events.csv"
    file_path.write_text(csv_content, encoding="utf-8")

    events = parse_events_csv(file_path)

    router, metrics, order_service, topn_service, autocomplete_service = build_router()
    replayer = EventReplayer(events_iterable=events, router=router)

    processed = replayer.run()

    assert processed == 3
    assert metrics.get_count("events_total") == 3
    assert metrics.get_count("event_type::purchase") == 2
    assert metrics.get_count("event_type::view") == 1

    assert order_service.pending_count() == 2
    assert topn_service.get_exact_count("Electronics", "p1") == 2
    assert autocomplete_service.get_score("p1") == 202  # purchase 100 + view 2 + purchase 100


def test_replayer_limit_stops_early(tmp_path: Path):
    csv_content = """event_id,timestamp_ms,event_type,user_id,session_id,product_id,sku,product_name,category,query_text,card_hash,ip_hash,order_type,amount,review_score,purchase_status
evt-1,1000,purchase,user-1,session-1,p1,SKU-001,iPhone 15,Electronics,,card-1,ip-1,express,100.0,,success
evt-2,1001,view,user-1,session-1,p1,SKU-001,iPhone 15,Electronics,,,,,,
evt-3,1002,purchase,user-2,session-2,p1,SKU-001,iPhone 15,Electronics,,card-2,ip-2,standard,100.0,,success
"""
    file_path = tmp_path / "events.csv"
    file_path.write_text(csv_content, encoding="utf-8")

    events = parse_events_csv(file_path)

    router, metrics, order_service, topn_service, autocomplete_service = build_router()
    replayer = EventReplayer(events_iterable=events, router=router)

    processed = replayer.run(limit=2)

    assert processed == 2
    assert metrics.get_count("events_total") == 2
    assert order_service.pending_count() == 1
    assert topn_service.get_exact_count("Electronics", "p1") == 1
    assert autocomplete_service.get_score("p1") == 102