from dataclasses import dataclass


@dataclass(slots=True)
class Order:
    order_id: str
    event_id: str
    product_id: str
    user_id: str
    timestamp_ms: int
    order_type: str
    amount: float