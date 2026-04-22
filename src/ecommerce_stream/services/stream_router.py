from __future__ import annotations

from ecommerce_stream.domain.events import Event
from ecommerce_stream.services.autocomplete_service import AutocompleteService
from ecommerce_stream.services.duplicate_detector import DuplicateDetector
from ecommerce_stream.services.fraud_detection import FraudDetectionService
from ecommerce_stream.services.metrics_service import MetricsService
from ecommerce_stream.services.order_processing import OrderProcessingService
from ecommerce_stream.services.topn_tracker import TopNTrackerService


class StreamRouter:
    """
    Central event-processing router.

    Flow:
    1. count total events
    2. register/check duplicates
    3. if duplicate -> stop downstream processing
    4. route non-duplicate events to:
       - order processing
       - fraud detection
       - top-N tracker
       - autocomplete updater
    5. record counters
    """

    def __init__(
        self,
        duplicate_detector: DuplicateDetector,
        order_service: OrderProcessingService,
        fraud_service: FraudDetectionService,
        topn_service: TopNTrackerService,
        autocomplete_service: AutocompleteService,
        metrics_service: MetricsService,
    ) -> None:
        self.duplicate_detector = duplicate_detector
        self.order_service = order_service
        self.fraud_service = fraud_service
        self.topn_service = topn_service
        self.autocomplete_service = autocomplete_service
        self.metrics = metrics_service

    def process_event(self, event: Event) -> dict[str, object]:
        self.metrics.increment("events_total", 1)
        self.metrics.increment(f"event_type::{event.event_type}", 1)

        is_duplicate = self.duplicate_detector.register(event.event_id)
        if is_duplicate:
            self.metrics.increment("duplicates_detected", 1)
            return {
                "duplicate": True,
                "alert": None,
                "order_created": None,
            }

        order = self.order_service.ingest_order_event(event)

        alert = self.fraud_service.process_event(event)
        if alert is not None:
            self.metrics.increment("fraud_alerts", 1)

        self.topn_service.process_event(event)
        self.autocomplete_service.process_event(event)

        return {
            "duplicate": False,
            "alert": alert,
            "order_created": order,
        }