from dataclasses import dataclass
from typing import Optional


@dataclass(slots=True)
class Event:
    event_id: str
    timestamp_ms: int
    event_type: str  # search, view, add_to_cart, purchase, return, review
    user_id: str
    session_id: str

    product_id: Optional[str] = None
    sku: Optional[str] = None
    product_name: Optional[str] = None
    category: Optional[str] = None
    query_text: Optional[str] = None

    card_hash: Optional[str] = None
    ip_hash: Optional[str] = None
    order_type: Optional[str] = None  # express, standard, scheduled

    amount: Optional[float] = None
    review_score: Optional[int] = None
    purchase_status: Optional[str] = None  # success, failed, pending