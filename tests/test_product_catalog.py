from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable
from ecommerce_stream.domain.product import Product
from ecommerce_stream.indexes.product_catalog import ProductCatalog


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


def test_add_product_and_get_by_product_id():
    catalog = make_catalog()
    product = make_product("p1", "SKU-001", "iPhone 15", "Electronics")

    catalog.add_product(product)

    recovered = catalog.get_by_product_id("p1")
    assert recovered is not None
    assert recovered.name == "iPhone 15"


def test_get_by_sku():
    catalog = make_catalog()
    product = make_product("p1", "SKU-001", "iPhone 15", "Electronics")

    catalog.add_product(product)

    recovered = catalog.get_by_sku("SKU-001")
    assert recovered is not None
    assert recovered.product_id == "p1"


def test_get_by_exact_name_returns_matching_products():
    catalog = make_catalog()

    p1 = make_product("p1", "SKU-001", "iPhone 15", "Electronics")
    p2 = make_product("p2", "SKU-002", "iPhone 15", "Electronics")
    p3 = make_product("p3", "SKU-003", "Galaxy S24", "Electronics")

    catalog.add_product(p1)
    catalog.add_product(p2)
    catalog.add_product(p3)

    results = catalog.get_by_exact_name("iphone 15")

    assert len(results) == 2
    recovered_ids = {p.product_id for p in results}
    assert recovered_ids == {"p1", "p2"}


def test_get_by_category_returns_all_products_in_category():
    catalog = make_catalog()

    p1 = make_product("p1", "SKU-001", "iPhone 15", "Electronics")
    p2 = make_product("p2", "SKU-002", "Galaxy S24", "Electronics")
    p3 = make_product("p3", "SKU-003", "Office Chair", "Furniture")

    catalog.add_product(p1)
    catalog.add_product(p2)
    catalog.add_product(p3)

    results = catalog.get_by_category("electronics")

    assert len(results) == 2
    recovered_ids = {p.product_id for p in results}
    assert recovered_ids == {"p1", "p2"}


def test_name_and_category_are_normalized():
    catalog = make_catalog()
    product = make_product("p1", "SKU-001", "   iPhone   15   ", "  Electronics ")

    catalog.add_product(product)

    by_name = catalog.get_by_exact_name("iphone 15")
    by_category = catalog.get_by_category("electronics")

    assert len(by_name) == 1
    assert len(by_category) == 1
    assert by_name[0].product_id == "p1"
    assert by_category[0].product_id == "p1"


def test_len_matches_number_of_products():
    catalog = make_catalog()

    catalog.add_product(make_product("p1", "SKU-001", "iPhone 15", "Electronics"))
    catalog.add_product(make_product("p2", "SKU-002", "Galaxy S24", "Electronics"))

    assert len(catalog) == 2