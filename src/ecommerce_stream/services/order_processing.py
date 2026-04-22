from ecommerce_stream.config import PRIORITY_MAP
from ecommerce_stream.domain.order import Order
from ecommerce_stream.domain.events import Event
from ecommerce_stream.data_structures.priority_queue import OrderPriorityQueue


class OrderProcessingService:
    """
    Service responsible for ingesting purchase events and enqueueing
    them according to business priority.

    Priority mapping:
        express   -> 0
        standard  -> 1
        scheduled -> 2
    """

    def __init__(self, priority_queue: OrderPriorityQueue) -> None:
        self.priority_queue = priority_queue
        self.processed_orders: list[Order] = []

    def ingest_order_event(self, event: Event) -> Order | None:
        """
        Convert a purchase event into an Order and insert it into the queue.

        Returns the created Order if the event is a valid purchase event.
        Otherwise returns None.
        """
        if event.event_type != "purchase":
            return None

        if not event.product_id:
            return None

        priority = PRIORITY_MAP.get(event.order_type or "standard", PRIORITY_MAP["standard"])

        order = Order(
            order_id=f"order-{event.event_id}",
            event_id=event.event_id,
            product_id=event.product_id,
            user_id=event.user_id,
            timestamp_ms=event.timestamp_ms,
            order_type=event.order_type or "standard",
            amount=event.amount or 0.0,
        )

        self.priority_queue.push(
            priority=priority,
            timestamp_ms=event.timestamp_ms,
            order=order,
        )

        return order

    def process_next(self) -> Order | None:
        """
        Pop and mark the next highest-priority order as processed.
        """
        order = self.priority_queue.pop()
        if order is not None:
            self.processed_orders.append(order)
        return order

    def pending_count(self) -> int:
        return len(self.priority_queue)

    def processed_count(self) -> int:
        return len(self.processed_orders)