from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from ecommerce_stream.config import (
    BLOOM_EXPECTED_ITEMS,
    BLOOM_FALSE_POSITIVE_RATE,
    CACHE_CAPACITY,
    CMS_DEPTH,
    CMS_WIDTH,
    TOP_N_DEFAULT,
)
from ecommerce_stream.data_structures.bloom_filter import BloomFilter
from ecommerce_stream.data_structures.count_min_sketch import CountMinSketch
from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable
from ecommerce_stream.data_structures.lru_cache import LRUCache
from ecommerce_stream.data_structures.priority_queue import OrderPriorityQueue
from ecommerce_stream.data_structures.trie import WeightedTrie
from ecommerce_stream.domain.product import Product
from ecommerce_stream.indexes.product_catalog import ProductCatalog
from ecommerce_stream.services.autocomplete_service import AutocompleteService
from ecommerce_stream.services.duplicate_detector import DuplicateDetector
from ecommerce_stream.services.fraud_detection import FraudDetectionService
from ecommerce_stream.services.metrics_service import MetricsService
from ecommerce_stream.services.order_processing import OrderProcessingService
from ecommerce_stream.services.search_service import SearchService
from ecommerce_stream.services.stream_router import StreamRouter
from ecommerce_stream.services.topn_tracker import TopNTrackerService
from ecommerce_stream.stream.event_replayer import EventReplayer


def load_products_csv(path: str | Path) -> list[Product]:
    """
    Load products from CSV.

    Expected columns:
    - product_id
    - sku
    - name
    - category
    - brand
    - price
    """
    products: list[Product] = []

    encodings_to_try = ["utf-8-sig", "utf-8", "cp1252", "latin-1"]
    delimiters_to_try = [",", ";"]

    last_error = None

    for encoding in encodings_to_try:
        for delimiter in delimiters_to_try:
            try:
                with open(path, "r", encoding=encoding, newline="") as file:
                    reader = csv.DictReader(file, delimiter=delimiter)
                    rows = list(reader)
                    fieldnames = [name.strip() for name in (reader.fieldnames or [])]

                if not rows:
                    return []

                normalized_map = {name.strip(): name for name in fieldnames}

                required = ["product_id", "sku", "name", "category", "price"]
                if not all(col in normalized_map for col in required):
                    continue

                parsed_products: list[Product] = []
                for row in rows:
                    parsed_products.append(
                        Product(
                            product_id=row[normalized_map["product_id"]].strip(),
                            sku=row[normalized_map["sku"]].strip(),
                            name=row[normalized_map["name"]].strip(),
                            category=row[normalized_map["category"]].strip(),
                            brand=row[normalized_map["brand"]].strip()
                            if "brand" in normalized_map and row.get(normalized_map["brand"])
                            else "Generic",
                            price=float(row[normalized_map["price"]]),
                        )
                    )

                return parsed_products

            except (UnicodeDecodeError, KeyError, ValueError) as exc:
                last_error = exc

    raise ValueError(
        "Could not parse products CSV. Check encoding, delimiter, and headers. "
        "Expected headers: product_id, sku, name, category, brand, price"
    ) from last_error


def build_app(products: Iterable[Product], events: Iterable) -> dict[str, object]:
    """
    Assemble the full application and return a component registry.
    """

    # Data structures
    sku_index = CuckooHashTable[str, str]()
    name_index = CuckooHashTable[str, list[str]]()
    category_index = CuckooHashTable[str, list[str]]()

    trie = WeightedTrie(k=5)
    bloom_filter = BloomFilter(
        expected_items=BLOOM_EXPECTED_ITEMS,
        false_positive_rate=BLOOM_FALSE_POSITIVE_RATE,
    )
    cms = CountMinSketch(width=CMS_WIDTH, depth=CMS_DEPTH)
    priority_queue = OrderPriorityQueue()
    cache = LRUCache(capacity=CACHE_CAPACITY)

    # Core containers and services
    catalog = ProductCatalog(
        sku_index=sku_index,
        name_index=name_index,
        category_index=category_index,
    )

    search_service = SearchService(catalog=catalog, cache=cache)
    duplicate_detector = DuplicateDetector(bloom_filter=bloom_filter)
    order_service = OrderProcessingService(priority_queue=priority_queue)
    fraud_service = FraudDetectionService()
    topn_service = TopNTrackerService(n=TOP_N_DEFAULT, cms=cms)
    autocomplete_service = AutocompleteService(trie=trie, catalog=catalog)
    metrics_service = MetricsService()

    # Preload products
    for product in products:
        catalog.add_product(product)
        topn_service.register_product(product)
        autocomplete_service.register_product(product, initial_score=0)

    router = StreamRouter(
        duplicate_detector=duplicate_detector,
        order_service=order_service,
        fraud_service=fraud_service,
        topn_service=topn_service,
        autocomplete_service=autocomplete_service,
        metrics_service=metrics_service,
    )

    replayer = EventReplayer(events_iterable=events, router=router)

    return {
        "catalog": catalog,
        "search_service": search_service,
        "duplicate_detector": duplicate_detector,
        "order_service": order_service,
        "fraud_service": fraud_service,
        "topn_service": topn_service,
        "autocomplete_service": autocomplete_service,
        "metrics_service": metrics_service,
        "router": router,
        "replayer": replayer,
    }