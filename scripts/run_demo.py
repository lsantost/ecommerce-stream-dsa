from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ecommerce_stream.app.cli import build_app, load_products_csv
from ecommerce_stream.config import (
    FRAUD_MAX_ATTEMPTS_PER_WINDOW,
    FRAUD_MAX_DISTINCT_IPS_PER_CARD,
    FRAUD_MAX_DISTINCT_USERS_PER_CARD,
    FRAUD_WINDOW_MS,
)
from ecommerce_stream.stream.parser import parse_events_csv


DEMO_AUTOCOMPLETE_PREFIXES = ["iph", "gal", "off"]
DEMO_LOOKUP_SKUS = ["SKU-001", "SKU-002", "SKU-004"]
DEMO_TOPN_CATEGORY = "Electronics"
LABEL_WIDTH = 32


def line(width: int = 84, char: str = "=") -> str:
    return char * width


def soft_line(width: int = 84, char: str = "-") -> str:
    return char * width


def section(title: str, index: int | None = None) -> None:
    print()
    print(soft_line())
    prefix = f"[{index}] " if index is not None else ""
    print(f"{prefix}{title}")
    print(soft_line())


def kv(label: str, value: Any, width: int = LABEL_WIDTH) -> None:
    print(f"{label:<{width}}: {value}")


def safe_get_counter(counters: dict[str, Any], *keys: str, default: int = 0) -> int:
    for key in keys:
        if key in counters:
            return counters[key]
    return default


def format_product(product: Any) -> str:
    if product is None:
        return "no encontrado"
    return f"{product.name} | {product.category} | {product.brand} | {product.price}"


def print_structures_summary(index: int = 0) -> None:
    section("STRUCTURES IN ACTION", index)
    print("- Bloom Filter      -> filtro temprano de eventos duplicados")
    print("- Heap              -> priorización de órdenes")
    print("- Deque + Dict      -> detección de fraude en ventana deslizante")
    print("- Cuckoo Hashing    -> búsqueda exacta por SKU")
    print("- Trie              -> autocompletado por prefijo")
    print("- Exact counters    -> ranking Top-N autoritativo")
    print("- Count-Min Sketch  -> frecuencia aproximada en paralelo")
    print("- LRU Cache         -> reutilización de búsquedas repetidas")


def print_stream_summary(metrics: dict[str, Any]) -> None:
    counters = metrics.get("counters", {})

    section("RESUMEN DEL STREAM", 1)
    kv("Eventos procesados", safe_get_counter(counters, "events_total"))
    kv("Eventos de búsqueda", safe_get_counter(counters, "event_type::search"))
    kv("Eventos de vista", safe_get_counter(counters, "event_type::view"))
    kv("Eventos de add_to_cart", safe_get_counter(counters, "event_type::add_to_cart"))
    kv("Eventos de compra", safe_get_counter(counters, "event_type::purchase"))
    kv("Eventos de review", safe_get_counter(counters, "event_type::review"))
    kv("Eventos de devolución", safe_get_counter(counters, "event_type::return"))
    kv("Interpretación", "el sistema procesó un stream mixto de eventos de e-commerce")


def print_duplicate_filter(app: dict[str, object], metrics: dict[str, Any]) -> None:
    counters = metrics.get("counters", {})
    duplicate_detector = app["duplicate_detector"]

    section("FILTRO DE DUPLICADOS (Bloom)", 2)
    kv("Pregunta de negocio", "¿este evento probablemente ya fue visto antes?")
    kv("Filtro probabilístico", "Bloom Filter")
    kv("Confirmación exacta", "Python set")
    kv("Eventos únicos registrados", duplicate_detector.seen_count())
    kv("Duplicados confirmados", safe_get_counter(counters, "duplicates_detected"))
    kv("Cómo funciona", "Bloom hace el pre-check y un set exacto confirma el duplicado")
    kv("Valor que entrega", "reduce reprocesamiento temprano sin exponer la lógica a falsos positivos")

    sample_candidates: list[Any] = []
    for attr_name in ["duplicate_candidates", "duplicates", "duplicate_event_ids", "seen_duplicates"]:
        if hasattr(duplicate_detector, attr_name):
            value = getattr(duplicate_detector, attr_name)
            if isinstance(value, (list, tuple)):
                sample_candidates = list(value)[:3]
                break

    if sample_candidates:
        print("Candidatos a duplicado:")
        for item in sample_candidates:
            print(f"  - {item}")
    else:
        kv("Candidatos a duplicado", "no expuestos por la interfaz actual")

    kv("Cómo funciona", "Bloom verifica si un event_id probablemente ya estaba presente")
    kv("Valor que entrega", "reduce reprocesamiento temprano usando muy poca memoria")


def collect_next_orders(order_service: Any, limit: int = 5) -> list[Any]:
    orders = []
    for _ in range(limit):
        order = order_service.process_next()
        if order is None:
            break
        orders.append(order)
    return orders


def print_order_priority(app: dict[str, object]) -> None:
    order_service = app["order_service"]
    next_orders = collect_next_orders(order_service, limit=5)

    section("PRIORIZACIÓN DE ÓRDENES (Heap)", 3)
    kv("Pregunta de negocio", "¿qué órdenes deben atenderse primero?")
    kv("Regla de prioridad", "express > standard > scheduled")
    kv("Vista mostrada", "siguiente orden de extracción, no arreglo interno del heap")

    if not next_orders:
        kv("Órdenes pendientes", "no hay órdenes disponibles")
    else:
        print("Próximas 5 órdenes a procesar:")
        for idx, order in enumerate(next_orders, start=1):
            order_id = getattr(order, "order_id", "unknown")
            order_type = getattr(order, "order_type", "unknown")
            user_id = getattr(order, "user_id", "unknown")
            product_id = getattr(order, "product_id", "unknown")
            amount = getattr(order, "amount", "unknown")
            print(
                f"  {idx}. {order_id:<16} | "
                f"{order_type:<9} | "
                f"{user_id:<10} | "
                f"{product_id:<6} | "
                f"{amount}"
            )

    kv("Cómo funciona", "el heap mantiene lista la siguiente orden de mayor prioridad")
    kv("Valor que entrega", "permite atender urgencias sin ordenar toda la cola")


def pick_one_alert_per_reason(alerts: list[Any]) -> list[Any]:
    selected: list[Any] = []
    seen_reasons: set[str] = set()

    for alert in alerts:
        reason = getattr(alert, "reason", "sin razón")
        if reason not in seen_reasons:
            selected.append(alert)
            seen_reasons.add(reason)

    return selected[:3]


def print_fraud_detection(app: dict[str, object], metrics: dict[str, Any]) -> None:
    counters = metrics.get("counters", {})
    fraud_service = app["fraud_service"]
    alerts = getattr(fraud_service, "alerts", [])
    sample_alerts = pick_one_alert_per_reason(alerts)

    section("DETECCIÓN DE FRAUDE (Sliding Window)", 4)
    kv("Pregunta de negocio", "¿la misma tarjeta se está usando de forma sospechosa en una ventana reciente?")
    kv("Ventana deslizante", f"{FRAUD_WINDOW_MS / 1000:.2f} segundos")
    kv("Máx. intentos por ventana", FRAUD_MAX_ATTEMPTS_PER_WINDOW)
    kv("Máx. usuarios distintos", FRAUD_MAX_DISTINCT_USERS_PER_CARD)
    kv("Máx. IPs distintas", FRAUD_MAX_DISTINCT_IPS_PER_CARD)
    kv("Alertas totales", safe_get_counter(counters, "fraud_alerts", default=len(alerts)))

    if not sample_alerts:
        kv("Alertas de ejemplo", "no se generaron alertas")
    else:
        print("Ejemplos de alertas detectadas:")
        for alert in sample_alerts:
            card_hash = getattr(alert, "card_hash", "unknown-card")
            reason = getattr(alert, "reason", "unknown reason")
            severity = getattr(alert, "severity", "unknown")
            timestamp_ms = getattr(alert, "timestamp_ms", "unknown")
            print(f"  - {card_hash} | {reason} | severity={severity} | ts={timestamp_ms}")

    kv("Cómo funciona", "un deque conserva compras recientes por tarjeta y expulsa eventos antiguos")
    kv("Valor que entrega", "identifica patrones sospechosos en tiempo real")


def print_exact_lookup(app: dict[str, object]) -> None:
    search_service = app["search_service"]

    section("BÚSQUEDA EXACTA (Cuckoo Hashing)", 5)
    kv("Pregunta de negocio", "¿qué producto exacto corresponde a un SKU dado?")

    print("Búsquedas ejecutadas:")
    for sku in DEMO_LOOKUP_SKUS:
        product = search_service.search_by_sku(sku)
        print(f"  - {sku:<8} -> {format_product(product)}")

    kv("Cómo funciona", "acceso hash-based directo por clave exacta")
    kv("Valor que entrega", "evita recorrer todo el catálogo para una búsqueda exacta")


def print_autocomplete(app: dict[str, object]) -> None:
    autocomplete_service = app["autocomplete_service"]

    section("AUTOCOMPLETADO (Trie)", 6)
    kv("Pregunta de negocio", "¿qué sugerencias debemos mostrar mientras el usuario escribe?")
    kv("Lógica de score", "purchase=+100 | add_to_cart=+10 | view=+2 | return=-30")

    for idx, prefix in enumerate(DEMO_AUTOCOMPLETE_PREFIXES, start=1):
        suggestions = autocomplete_service.suggest(prefix, limit=5)

        print()
        kv(f"Ejemplo {idx} - Prefix query", prefix)
        kv("Matches found", len(suggestions))

        if not suggestions:
            kv("Top suggestions", "ninguna")
            continue

        print("Top suggestions:")
        for item in suggestions:
            name = item.get("name", "unknown")
            score = item.get("score", "unknown")
            category = item.get("category", "unknown")
            print(f"  - {name:<22} | score={score:<6} | category={category}")

    print()
    kv("Cómo funciona", "el trie navega la ruta del prefijo en lugar de escanear todos los nombres")
    kv("Valor que entrega", "sugerencias rápidas y mejor experiencia de búsqueda")


def print_topn(app: dict[str, object]) -> None:
    topn_service = app["topn_service"]
    category = DEMO_TOPN_CATEGORY
    topn = topn_service.get_topn(category)

    section("TOP-N PRODUCTOS", 7)
    kv("Pregunta de negocio", "¿qué productos dominan las ventas recientes de Electronics?")
    kv("Categoría", category)

    if not topn:
        kv("Top products", "ninguno")
    else:
        print("Top products:")
        for idx, (score, product_id) in enumerate(topn[:5], start=1):
            exact_count = topn_service.get_exact_count(category, product_id)
            estimated_count = topn_service.get_estimated_count(category, product_id)
            print(
                f"  {idx}. {product_id:<8} | exact_sales={exact_count:<4} | "
                f"cms_estimate={estimated_count}"
            )

    kv("Cómo funciona", "actualiza conteos exactos incrementalmente y mantiene el ranking listo")
    kv("Valor que entrega", "evita recomputar el ranking completo desde cero")


def print_cache(app: dict[str, object]) -> None:
    search_service = app["search_service"]

    _ = search_service.search_by_sku("SKU-001")
    _ = search_service.search_by_sku("SKU-001")
    _ = search_service.search_by_category("Electronics")
    _ = search_service.search_by_category("Electronics")
    _ = search_service.search_by_exact_name("iPhone 15")
    _ = search_service.search_by_exact_name("iPhone 15")

    cache_stats = search_service.cache_stats() or {}

    section("CACHÉ (LRU)", 8)
    kv("Pregunta de negocio", "¿las búsquedas repetidas se están reutilizando eficientemente?")
    kv("Búsquedas repetidas", "ejecutadas")
    kv("Tamaño actual", cache_stats.get("size", 0))
    kv("Capacidad", cache_stats.get("capacity", 0))
    kv("Hits", cache_stats.get("hits", 0))
    kv("Misses", cache_stats.get("misses", 0))
    kv("Hit rate", round(cache_stats.get("hit_rate", 0.0), 4))
    kv("Valor que entrega", "abarata búsquedas repetidas mediante reutilización")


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
    _processed = app["replayer"].run()
    metrics = app["metrics_service"].snapshot()

    print(line())
    print("DEMO DE E-COMMERCE STREAM PROCESSING")
    print(line())

    print_structures_summary(index=0)
    print_stream_summary(metrics)
    print_duplicate_filter(app, metrics)
    print_order_priority(app)
    print_fraud_detection(app, metrics)
    print_exact_lookup(app)
    print_autocomplete(app)
    print_topn(app)
    print_cache(app)

    print()
    print(line())
    print("FIN DE LA DEMO")
    print(line())


if __name__ == "__main__":
    main()