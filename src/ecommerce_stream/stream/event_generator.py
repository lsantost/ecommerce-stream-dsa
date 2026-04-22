from __future__ import annotations

import csv
import random
from dataclasses import asdict
from pathlib import Path
from typing import Iterable

from ecommerce_stream.domain.events import Event
from ecommerce_stream.domain.product import Product


class EventGenerator:
    """
    Synthetic event generator for the e-commerce stream project.

    Goals:
    - create realistic event mixes
    - bias product selection toward popular products
    - inject a small number of suspicious fraud patterns
    - optionally inject duplicate event IDs
    """

    EVENT_TYPES = (
        ("search", 0.35),
        ("view", 0.30),
        ("add_to_cart", 0.15),
        ("purchase", 0.12),
        ("return", 0.03),
        ("review", 0.05),
    )

    ORDER_TYPES = (
        ("express", 0.20),
        ("standard", 0.65),
        ("scheduled", 0.15),
    )

    def __init__(self, seed: int = 42) -> None:
        self.random = random.Random(seed)

    def generate_events(
        self,
        products: list[Product],
        num_events: int,
        start_timestamp_ms: int = 1_700_000_000_000,
        duplicate_rate: float = 0.01,
        fraud_rate: float = 0.01,
        num_users: int = 500,
    ) -> list[Event]:
        if not products:
            raise ValueError("products list cannot be empty")
        if num_events <= 0:
            raise ValueError("num_events must be greater than 0")
        if not (0 <= duplicate_rate < 1):
            raise ValueError("duplicate_rate must be in [0, 1)")
        if not (0 <= fraud_rate < 1):
            raise ValueError("fraud_rate must be in [0, 1)")

        events: list[Event] = []
        recent_event_ids: list[str] = []

        # heavy-tail-ish popularity weights
        product_weights = self._zipf_like_weights(len(products))

        # prebuild users/sessions/cards/ips
        user_ids = [f"user-{i}" for i in range(1, num_users + 1)]
        card_pool = [f"card-{i}" for i in range(1, max(50, num_users // 2) + 1)]
        ip_pool = [f"ip-{i}" for i in range(1, max(100, num_users) + 1)]

        timestamp_ms = start_timestamp_ms

        for i in range(num_events):
            timestamp_ms += self.random.randint(1, 20)

            # duplicate injection
            if recent_event_ids and self.random.random() < duplicate_rate:
                duplicated_id = self.random.choice(recent_event_ids)
                event = self._make_random_event(
                    event_id=duplicated_id,
                    timestamp_ms=timestamp_ms,
                    products=products,
                    product_weights=product_weights,
                    user_ids=user_ids,
                    card_pool=card_pool,
                    ip_pool=ip_pool,
                )
                events.append(event)
                continue

            event_id = f"evt-{i + 1}"

            # fraud burst injection
            if self.random.random() < fraud_rate:
                suspicious_events = self._make_fraud_burst(
                    base_event_index=i + 1,
                    base_timestamp_ms=timestamp_ms,
                    products=products,
                    product_weights=product_weights,
                    ip_pool=ip_pool,
                )
                for ev in suspicious_events:
                    if len(events) >= num_events:
                        break
                    events.append(ev)
                    recent_event_ids.append(ev.event_id)
                timestamp_ms += len(suspicious_events)
                continue

            event = self._make_random_event(
                event_id=event_id,
                timestamp_ms=timestamp_ms,
                products=products,
                product_weights=product_weights,
                user_ids=user_ids,
                card_pool=card_pool,
                ip_pool=ip_pool,
            )
            events.append(event)
            recent_event_ids.append(event.event_id)

            if len(recent_event_ids) > 1000:
                recent_event_ids.pop(0)

        return events[:num_events]

    def write_events_csv(self, path: str | Path, events: Iterable[Event]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            "event_id",
            "timestamp_ms",
            "event_type",
            "user_id",
            "session_id",
            "product_id",
            "sku",
            "product_name",
            "category",
            "query_text",
            "card_hash",
            "ip_hash",
            "order_type",
            "amount",
            "review_score",
            "purchase_status",
        ]

        with open(path, "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()

            for event in events:
                row = asdict(event)
                writer.writerow(row)

    def _make_random_event(
        self,
        event_id: str,
        timestamp_ms: int,
        products: list[Product],
        product_weights: list[float],
        user_ids: list[str],
        card_pool: list[str],
        ip_pool: list[str],
    ) -> Event:
        event_type = self._weighted_choice(self.EVENT_TYPES)
        product = self.random.choices(products, weights=product_weights, k=1)[0]

        user_id = self.random.choice(user_ids)
        session_id = f"session-{self.random.randint(1, 100000)}"

        query_text = None
        card_hash = None
        ip_hash = None
        order_type = None
        amount = None
        review_score = None
        purchase_status = None

        if event_type == "search":
            query_text = self._make_search_query(product)
            # search may or may not include product context
            product_id = None
            sku = None
            product_name = None
            category = None
        else:
            product_id = product.product_id
            sku = product.sku
            product_name = product.name
            category = product.category

        if event_type in {"purchase", "return"}:
            card_hash = self.random.choice(card_pool)
            ip_hash = self.random.choice(ip_pool)
            order_type = self._weighted_choice(self.ORDER_TYPES)
            amount = product.price
            purchase_status = "success"

        if event_type == "review":
            review_score = self.random.randint(1, 5)

        return Event(
            event_id=event_id,
            timestamp_ms=timestamp_ms,
            event_type=event_type,
            user_id=user_id,
            session_id=session_id,
            product_id=product_id,
            sku=sku,
            product_name=product_name,
            category=category,
            query_text=query_text,
            card_hash=card_hash,
            ip_hash=ip_hash,
            order_type=order_type,
            amount=amount,
            review_score=review_score,
            purchase_status=purchase_status,
        )

    def _make_fraud_burst(
        self,
        base_event_index: int,
        base_timestamp_ms: int,
        products: list[Product],
        product_weights: list[float],
        ip_pool: list[str],
    ) -> list[Event]:
        """
        Create a small burst of suspicious purchases:
        same card, multiple users, close timestamps.
        """
        suspicious_card = f"fraud-card-{base_event_index}"
        burst_size = self.random.randint(3, 5)
        product = self.random.choices(products, weights=product_weights, k=1)[0]

        events: list[Event] = []
        for j in range(burst_size):
            events.append(
                Event(
                    event_id=f"evt-fraud-{base_event_index}-{j}",
                    timestamp_ms=base_timestamp_ms + j,
                    event_type="purchase",
                    user_id=f"fraud-user-{j}",
                    session_id=f"fraud-session-{base_event_index}-{j}",
                    product_id=product.product_id,
                    sku=product.sku,
                    product_name=product.name,
                    category=product.category,
                    query_text=None,
                    card_hash=suspicious_card,
                    ip_hash=self.random.choice(ip_pool),
                    order_type="standard",
                    amount=product.price,
                    review_score=None,
                    purchase_status="success",
                )
            )
        return events

    def _make_search_query(self, product: Product) -> str:
        options = [
            product.name,
            product.brand,
            product.category,
            f"{product.brand} {product.category}",
            product.name.split()[0],
        ]
        return self.random.choice(options)

    def _weighted_choice(self, weighted_items: tuple[tuple[str, float], ...]) -> str:
        items = [item for item, _ in weighted_items]
        weights = [weight for _, weight in weighted_items]
        return self.random.choices(items, weights=weights, k=1)[0]

    def _zipf_like_weights(self, n: int) -> list[float]:
        # 1/rank style weights, normalized not required for random.choices
        return [1 / (i + 1) for i in range(n)]