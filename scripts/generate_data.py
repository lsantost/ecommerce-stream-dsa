from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ecommerce_stream.app.cli import load_products_csv
from ecommerce_stream.stream.event_generator import EventGenerator


def main() -> None:
    products_path = PROJECT_ROOT / "data" / "products.csv"
    output_dir = PROJECT_ROOT / "data"

    if not products_path.exists():
        print(f"[ERROR] Missing products file: {products_path}")
        return

    products = load_products_csv(products_path)
    generator = EventGenerator(seed=42)

    sizes = {
        "events_small.csv": 1_000,
        "events_medium.csv": 10_000,
        "events_large.csv": 100_000,
    }

    for filename, size in sizes.items():
        events = generator.generate_events(
            products=products,
            num_events=size,
            duplicate_rate=0.01,
            fraud_rate=0.01,
            num_users=1000,
        )
        output_path = output_dir / filename
        generator.write_events_csv(output_path, events)
        print(f"[OK] Generated {size} events -> {output_path}")


if __name__ == "__main__":
    main()