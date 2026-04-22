from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ecommerce_stream.app.cli import build_app, load_products_csv
from ecommerce_stream.stream.parser import parse_events_csv


def main() -> None:
    products_path = PROJECT_ROOT / "data" / "products.csv"
    events_path = PROJECT_ROOT / "data" / "events_small.csv"

    if not products_path.exists():
        print(f"[ERROR] Missing products file: {products_path}")
        return

    if not events_path.exists():
        print(f"[ERROR] Missing events file: {events_path}")
        return

    products = load_products_csv(products_path)
    events = parse_events_csv(events_path)

    app = build_app(products=products, events=events)

    processed = app["replayer"].run()

    print("\n=== DEMO SUMMARY ===")
    print(f"Events processed: {processed}")

    metrics = app["metrics_service"].snapshot()
    print("\nMetrics:")
    print(metrics)

    print("\nTop-N for Electronics:")
    print(app["topn_service"].get_topn("Electronics"))

    print("\nAutocomplete for 'iph':")
    print(app["autocomplete_service"].suggest("iph", limit=5))

    print("\nNext 5 orders to process:")
    for _ in range(5):
        order = app["order_service"].process_next()
        if order is None:
            break
        print(order)

    print("\nFraud alerts:")
    for alert in app["fraud_service"].alerts[:10]:
        print(alert)

    print("\nSearch by SKU 'SKU-001':")
    print(app["search_service"].search_by_sku("SKU-001"))

    print("\nRepeated searches to demonstrate cache:")
    _ = app["search_service"].search_by_sku("SKU-001")
    _ = app["search_service"].search_by_sku("SKU-001")
    _ = app["search_service"].search_by_category("Electronics")
    _ = app["search_service"].search_by_category("Electronics")
    _ = app["search_service"].search_by_exact_name("iPhone 15")
    _ = app["search_service"].search_by_exact_name("iPhone 15")

    print("\nCache stats:")
    print(app["search_service"].cache_stats())


if __name__ == "__main__":
    main()