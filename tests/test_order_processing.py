from ecommerce_stream.data_structures.priority_queue import OrderPriorityQueue
from ecommerce_stream.domain.events import Event
from ecommerce_stream.services.order_processing import OrderProcessingService


def make_purchase_event(
    event_id: str,
    timestamp_ms: int,
    order_type: str,
    product_id: str = "prod-1",
    amount: float = 99.9,
) -> Event:
    return Event(
        event_id=event_id,
        timestamp_ms=timestamp_ms,
        event_type="purchase",
        user_id="user-1",
        session_id="session-1",
        product_id=product_id,
        sku="SKU-001",
        product_name="Test Product",
        category="electronics",
        query_text=None,
        card_hash="card-123",
        ip_hash="ip-123",
        order_type=order_type,
        amount=amount,
        review_score=None,
        purchase_status="success",
    )


def test_ingest_order_event_enqueues_purchase():
    pq = OrderPriorityQueue()
    service = OrderProcessingService(priority_queue=pq)

    event = make_purchase_event("evt-1", 1000, "express")
    order = service.ingest_order_event(event)

    assert order is not None
    assert service.pending_count() == 1
    assert order.order_id == "order-evt-1"
    assert order.order_type == "express"


def test_non_purchase_event_is_ignored():
    pq = OrderPriorityQueue()
    service = OrderProcessingService(priority_queue=pq)

    event = Event(
        event_id="evt-2",
        timestamp_ms=1000,
        event_type="view",
        user_id="user-1",
        session_id="session-1",
        product_id="prod-1",
        sku="SKU-001",
        product_name="Test Product",
        category="electronics",
    )

    order = service.ingest_order_event(event)

    assert order is None
    assert service.pending_count() == 0


def test_process_next_respects_priority_order():
    pq = OrderPriorityQueue()
    service = OrderProcessingService(priority_queue=pq)

    scheduled = make_purchase_event("evt-1", 1000, "scheduled")
    standard = make_purchase_event("evt-2", 1001, "standard")
    express = make_purchase_event("evt-3", 1002, "express")

    service.ingest_order_event(scheduled)
    service.ingest_order_event(standard)
    service.ingest_order_event(express)

    first = service.process_next()
    second = service.process_next()
    third = service.process_next()

    assert first is not None and first.order_type == "express"
    assert second is not None and second.order_type == "standard"
    assert third is not None and third.order_type == "scheduled"

    assert service.pending_count() == 0
    assert service.processed_count() == 3


def test_missing_order_type_defaults_to_standard():
    pq = OrderPriorityQueue()
    service = OrderProcessingService(priority_queue=pq)

    event = make_purchase_event("evt-4", 1000, "standard")
    event.order_type = None

    order = service.ingest_order_event(event)

    assert order is not None
    assert order.order_type == "standard"

    processed = service.process_next()
    assert processed is not None
    assert processed.order_type == "standard"