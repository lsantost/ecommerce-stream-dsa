from __future__ import annotations

from ecommerce_stream.domain.product import Product
from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable
from ecommerce_stream.utils.normalization import normalize_category, normalize_name


class ProductCatalog:
    """
    In-memory product catalog with multiple indexes.

    Indexes:
    - sku_index: exact SKU -> product_id
    - name_index: normalized exact product name -> list[product_id]
    - category_index: normalized category -> list[product_id]
    """

    def __init__(
        self,
        sku_index: CuckooHashTable[str, str],
        name_index: CuckooHashTable[str, list[str]],
        category_index: CuckooHashTable[str, list[str]],
    ) -> None:
        self.products: dict[str, Product] = {}
        self.sku_index = sku_index
        self.name_index = name_index
        self.category_index = category_index

    def add_product(self, product: Product) -> None:
        """
        Add a product to the catalog and update all indexes.

        If the product_id already exists, it overwrites the stored product
        and refreshes index values based on current product data.
        """
        self.products[product.product_id] = product

        # SKU -> single product_id
        self.sku_index.put(product.sku, product.product_id)

        # Exact normalized name -> list of product_ids
        normalized_name = normalize_name(product.name)
        existing_name_ids = self.name_index.get(normalized_name) or []
        if product.product_id not in existing_name_ids:
            existing_name_ids = existing_name_ids + [product.product_id]
        self.name_index.put(normalized_name, existing_name_ids)

        # Normalized category -> list of product_ids
        normalized_category = normalize_category(product.category)
        existing_category_ids = self.category_index.get(normalized_category) or []
        if product.product_id not in existing_category_ids:
            existing_category_ids = existing_category_ids + [product.product_id]
        self.category_index.put(normalized_category, existing_category_ids)

    def get_by_product_id(self, product_id: str) -> Product | None:
        return self.products.get(product_id)

    def get_by_sku(self, sku: str) -> Product | None:
        product_id = self.sku_index.get(sku)
        if product_id is None:
            return None
        return self.products.get(product_id)

    def get_by_exact_name(self, name: str) -> list[Product]:
        normalized_name = normalize_name(name)
        product_ids = self.name_index.get(normalized_name) or []
        return [self.products[pid] for pid in product_ids if pid in self.products]

    def get_by_category(self, category: str) -> list[Product]:
        normalized_category = normalize_category(category)
        product_ids = self.category_index.get(normalized_category) or []
        return [self.products[pid] for pid in product_ids if pid in self.products]

    def __len__(self) -> int:
        return len(self.products)