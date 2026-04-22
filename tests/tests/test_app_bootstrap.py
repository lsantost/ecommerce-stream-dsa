from ecommerce_stream.app.cli import build_app
from ecommerce_stream.domain.events import Event
from ecommerce_stream.domain.product import Product


def test_build_app_returns_expected_components():
    products = [
        Product(
            product_id="p1",
            sku="SKU-001",
            name="iPhone 15",
            category="Electronics",
            brand="Generic",
            price=100.0,
        )
    ]

    events = [
        Event(
            event_id="evt-1",
            timestamp_ms=1000,
            event_type="view",
            user_id="user-1",
            session_id="session-1",
            product_id="p1",
            sku="SKU-001",
            product_name="iPhone 15",
            category="Electronics",
        )
    ]

    app = build_app(products=products, events=events)

    expected_keys = {
        "catalog",
        "search_service",
        "duplicate_detector",
        "order_service",
        "fraud_service",
        "topn_service",
        "autocomplete_service",
        "metrics_service",
        "router",
        "replayer",
    }

    assert expected_keys.issubset(app.keys())