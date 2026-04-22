from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable
from ecommerce_stream.data_structures.trie import WeightedTrie
from ecommerce_stream.domain.events import Event
from ecommerce_stream.domain.product import Product
from ecommerce_stream.indexes.product_catalog import ProductCatalog
from ecommerce_stream.services.autocomplete_service import AutocompleteService


def make_catalog() -> ProductCatalog:
    return ProductCatalog(
        sku_index=CuckooHashTable(),
        name_index=CuckooHashTable(),
        category_index=CuckooHashTable(),
    )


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


def make_event(
    event_id: str,
    event_type: str,
    product_id: str,
) -> Event:
    return Event(
        event_id=event_id,
        timestamp_ms=1000,
        event_type=event_type,
        user_id="user-1",
        session_id="session-1",
        product_id=product_id,
        sku=None,
        product_name=None,
        category=None,
        query_text=None,
        card_hash=None,
        ip_hash=None,
        order_type=None,
        amount=None,
        review_score=None,
        purchase_status=None,
    )


def test_register_product_and_suggest():
    catalog = make_catalog()
    trie = WeightedTrie(k=5)
    service = AutocompleteService(trie=trie, catalog=catalog)

    product = make_product("p1", "SKU-001", "iPhone 15", "Electronics")
    catalog.add_product(product)
    service.register_product(product, initial_score=50)

    result = service.suggest("iph")

    assert len(result) == 1
    assert result[0]["product_id"] == "p1"
    assert result[0]["name"] == "iPhone 15"
    assert result[0]["score"] == 50


def test_process_view_event_increases_score():
    catalog = make_catalog()
    trie = WeightedTrie(k=5)
    service = AutocompleteService(trie=trie, catalog=catalog)

    product = make_product("p1", "SKU-001", "iPhone 15", "Electronics")
    catalog.add_product(product)
    service.register_product(product, initial_score=0)

    service.process_event(make_event("evt-1", "view", "p1"))

    assert service.get_score("p1") == 2
    result = service.suggest("iph")
    assert result[0]["score"] == 2


def test_purchase_outweighs_views():
    catalog = make_catalog()
    trie = WeightedTrie(k=5)
    service = AutocompleteService(trie=trie, catalog=catalog)

    p1 = make_product("p1", "SKU-001", "iPhone 15", "Electronics")
    p2 = make_product("p2", "SKU-002", "iPhone 15 Pro", "Electronics")

    catalog.add_product(p1)
    catalog.add_product(p2)

    service.register_product(p1, initial_score=0)
    service.register_product(p2, initial_score=0)

    service.process_event(make_event("evt-1", "view", "p1"))       # +2
    service.process_event(make_event("evt-2", "view", "p1"))       # +2
    service.process_event(make_event("evt-3", "purchase", "p2"))   # +100

    result = service.suggest("iph")

    assert result[0]["product_id"] == "p2"
    assert result[0]["score"] == 100
    assert result[1]["product_id"] == "p1"
    assert result[1]["score"] == 4


def test_return_event_reduces_score():
    catalog = make_catalog()
    trie = WeightedTrie(k=5)
    service = AutocompleteService(trie=trie, catalog=catalog)

    product = make_product("p1", "SKU-001", "iPhone 15", "Electronics")
    catalog.add_product(product)
    service.register_product(product, initial_score=100)

    service.process_event(make_event("evt-1", "return", "p1"))

    assert service.get_score("p1") == 70
    result = service.suggest("iph")
    assert result[0]["score"] == 70


def test_unknown_product_event_is_ignored():
    catalog = make_catalog()
    trie = WeightedTrie(k=5)
    service = AutocompleteService(trie=trie, catalog=catalog)

    service.process_event(make_event("evt-1", "purchase", "missing-product"))

    assert service.get_score("missing-product") == 0
    assert service.suggest("iph") == []


def test_non_scoring_event_does_nothing():
    catalog = make_catalog()
    trie = WeightedTrie(k=5)
    service = AutocompleteService(trie=trie, catalog=catalog)

    product = make_product("p1", "SKU-001", "iPhone 15", "Electronics")
    catalog.add_product(product)
    service.register_product(product, initial_score=10)

    service.process_event(make_event("evt-1", "review", "p1"))

    assert service.get_score("p1") == 10
    result = service.suggest("iph")
    assert result[0]["score"] == 10