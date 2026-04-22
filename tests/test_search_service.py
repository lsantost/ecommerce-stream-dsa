from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable
from ecommerce_stream.data_structures.lru_cache import LRUCache
from ecommerce_stream.domain.product import Product
from ecommerce_stream.indexes.product_catalog import ProductCatalog
from ecommerce_stream.services.search_service import SearchService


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


def test_search_by_sku_returns_product():
    catalog = make_catalog()
    catalog.add_product(make_product("p1", "SKU-001", "iPhone 15", "Electronics"))

    service = SearchService(catalog=catalog)

    result = service.search_by_sku("SKU-001")

    assert result is not None
    assert result.product_id == "p1"


def test_search_by_exact_name_returns_matching_products():
    catalog = make_catalog()
    catalog.add_product(make_product("p1", "SKU-001", "iPhone 15", "Electronics"))
    catalog.add_product(make_product("p2", "SKU-002", "iPhone 15", "Electronics"))
    catalog.add_product(make_product("p3", "SKU-003", "Galaxy S24", "Electronics"))

    service = SearchService(catalog=catalog)

    result = service.search_by_exact_name("iphone 15")

    assert len(result) == 2
    assert {p.product_id for p in result} == {"p1", "p2"}


def test_search_by_category_returns_matching_products():
    catalog = make_catalog()
    catalog.add_product(make_product("p1", "SKU-001", "iPhone 15", "Electronics"))
    catalog.add_product(make_product("p2", "SKU-002", "Galaxy S24", "Electronics"))
    catalog.add_product(make_product("p3", "SKU-003", "Desk", "Furniture"))

    service = SearchService(catalog=catalog)

    result = service.search_by_category("electronics")

    assert len(result) == 2
    assert {p.product_id for p in result} == {"p1", "p2"}


def test_search_service_uses_cache_for_sku_and_tracks_hits_misses():
    catalog = make_catalog()
    catalog.add_product(make_product("p1", "SKU-001", "iPhone 15", "Electronics"))

    cache = LRUCache(capacity=10)
    service = SearchService(catalog=catalog, cache=cache)

    # first call -> miss
    result_1 = service.search_by_sku("SKU-001")
    # second call -> hit
    result_2 = service.search_by_sku("SKU-001")

    assert result_1 is not None
    assert result_2 is not None
    assert result_1.product_id == "p1"
    assert result_2.product_id == "p1"

    stats = service.cache_stats()
    assert stats is not None
    assert stats["hits"] == 1
    assert stats["misses"] == 1
    assert stats["hit_rate"] == 0.5


def test_search_service_uses_normalized_cache_keys():
    catalog = make_catalog()
    catalog.add_product(make_product("p1", "SKU-001", "iPhone 15", " Electronics "))

    cache = LRUCache(capacity=10)
    service = SearchService(catalog=catalog, cache=cache)

    result_1 = service.search_by_category("electronics")
    result_2 = service.search_by_category("  Electronics   ")

    assert len(result_1) == 1
    assert len(result_2) == 1

    stats = service.cache_stats()
    assert stats is not None
    assert stats["hits"] == 1
    assert stats["misses"] == 1
    assert cache.contains(("category", "electronics")) is True


def test_lru_cache_eviction_policy():
    cache = LRUCache(capacity=2)

    cache.put(("sku", "SKU-001"), "p1")
    cache.put(("sku", "SKU-002"), "p2")
    _ = cache.get(("sku", "SKU-001"))  # refresh p1
    cache.put(("sku", "SKU-003"), "p3")  # should evict p2

    assert cache.contains(("sku", "SKU-001")) is True
    assert cache.contains(("sku", "SKU-002")) is False
    assert cache.contains(("sku", "SKU-003")) is True


def test_cache_stats_start_at_zero():
    cache = LRUCache(capacity=5)
    stats = cache.stats()

    assert stats["hits"] == 0
    assert stats["misses"] == 0
    assert stats["hit_rate"] == 0.0