from dataclasses import dataclass


@dataclass(slots=True)
class Product:
    product_id: str
    sku: str
    name: str
    category: str
    brand: str
    price: float