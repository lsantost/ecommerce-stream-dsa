from ecommerce_stream.config import FRAUD_WINDOW_MS
from ecommerce_stream.domain.events import Event
from ecommerce_stream.services.fraud_detection import FraudDetectionService


def make_purchase_event(
    event_id: str,
    timestamp_ms: int,
    card_hash: str,
    user_id: str = "user-1",
    ip_hash: str = "ip-1",
) -> Event:
    return Event(
        event_id=event_id,
        timestamp_ms=timestamp_ms,
        event_type="purchase",
        user_id=user_id,
        session_id="session-1",
        product_id="p1",
        sku="SKU-001",
        product_name="Phone",
        category="Electronics",
        query_text=None,
        card_hash=card_hash,
        ip_hash=ip_hash,
        order_type="standard",
        amount=100.0,
        review_score=None,
        purchase_status="success",
    )


def test_non_purchase_event_is_ignored():
    service = FraudDetectionService()

    event = Event(
        event_id="evt-1",
        timestamp_ms=1000,
        event_type="view",
        user_id="user-1",
        session_id="session-1",
        product_id="p1",
        card_hash="card-1",
        ip_hash="ip-1",
    )

    alert = service.process_event(event)

    assert alert is None
    assert len(service.alerts) == 0


def test_missing_card_hash_is_ignored():
    service = FraudDetectionService()

    event = Event(
        event_id="evt-1",
        timestamp_ms=1000,
        event_type="purchase",
        user_id="user-1",
        session_id="session-1",
        product_id="p1",
        card_hash=None,
        ip_hash="ip-1",
    )

    alert = service.process_event(event)

    assert alert is None
    assert len(service.alerts) == 0


def test_same_card_many_attempts_triggers_alert():
    service = FraudDetectionService()

    alerts = []
    for i in range(5):
        alert = service.process_event(
            make_purchase_event(
                event_id=f"evt-{i}",
                timestamp_ms=1000 + i,
                card_hash="card-1",
                user_id="user-1",
                ip_hash="ip-1",
            )
        )
        alerts.append(alert)

    assert alerts[-1] is not None
    assert alerts[-1].reason == "too many attempts with same card in sliding window"
    assert len(service.alerts) == 1


def test_same_card_multiple_users_triggers_alert():
    service = FraudDetectionService()

    service.process_event(make_purchase_event("evt-1", 1000, "card-1", user_id="u1", ip_hash="ip-1"))
    service.process_event(make_purchase_event("evt-2", 1001, "card-1", user_id="u2", ip_hash="ip-1"))
    alert = service.process_event(make_purchase_event("evt-3", 1002, "card-1", user_id="u3", ip_hash="ip-1"))

    assert alert is not None
    assert alert.reason == "same card used by multiple users in sliding window"


def test_same_card_multiple_ips_triggers_alert():
    service = FraudDetectionService()

    service.process_event(make_purchase_event("evt-1", 1000, "card-1", user_id="u1", ip_hash="ip-1"))
    service.process_event(make_purchase_event("evt-2", 1001, "card-1", user_id="u1", ip_hash="ip-2"))
    alert = service.process_event(make_purchase_event("evt-3", 1002, "card-1", user_id="u1", ip_hash="ip-3"))

    assert alert is not None
    assert alert.reason == "same card used from multiple IPs in sliding window"


def test_old_attempts_are_evicted_from_window():
    service = FraudDetectionService()

    service.process_event(make_purchase_event("evt-1", 1000, "card-1"))
    service.process_event(make_purchase_event("evt-2", 1100, "card-1"))

    future_time = 1000 + FRAUD_WINDOW_MS + 10
    count = service.get_recent_attempt_count("card-1", future_time)

    assert count <= 1


def test_no_alert_for_normal_low_volume_usage():
    service = FraudDetectionService()

    alert1 = service.process_event(make_purchase_event("evt-1", 1000, "card-1", user_id="u1", ip_hash="ip-1"))
    alert2 = service.process_event(make_purchase_event("evt-2", 2000, "card-1", user_id="u1", ip_hash="ip-1"))

    assert alert1 is None
    assert alert2 is None
    assert len(service.alerts) == 0