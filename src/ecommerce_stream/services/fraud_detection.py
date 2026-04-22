from __future__ import annotations

from collections import defaultdict, deque

from ecommerce_stream.config import (
    FRAUD_MAX_ATTEMPTS_PER_WINDOW,
    FRAUD_MAX_DISTINCT_IPS_PER_CARD,
    FRAUD_MAX_DISTINCT_USERS_PER_CARD,
    FRAUD_WINDOW_MS,
)
from ecommerce_stream.domain.alert import FraudAlert
from ecommerce_stream.domain.events import Event


class FraudDetectionService:
    """
    Sliding-window fraud detector.

    Current suspicious patterns:
    1. Same card used too many times inside the time window
    2. Same card used by too many distinct users inside the time window
    3. Same card used from too many distinct IPs inside the time window
    """

    def __init__(self) -> None:
        self.card_attempts: dict[str, deque[tuple[int, str, str | None]]] = defaultdict(deque)
        self.alerts: list[FraudAlert] = []

    def process_event(self, event: Event) -> FraudAlert | None:
        """
        Process a purchase event and return an alert if suspicious behavior is detected.
        """
        if event.event_type != "purchase":
            return None

        if not event.card_hash:
            return None

        dq = self.card_attempts[event.card_hash]
        self._evict_old(dq, event.timestamp_ms)
        dq.append((event.timestamp_ms, event.user_id, event.ip_hash))

        users = set()
        ips = set()

        for _, user_id, ip_hash in dq:
            users.add(user_id)
            if ip_hash:
                ips.add(ip_hash)

        if len(dq) >= FRAUD_MAX_ATTEMPTS_PER_WINDOW:
            return self._raise_alert(
                event=event,
                reason="too many attempts with same card in sliding window",
                severity="high",
            )

        if len(users) >= FRAUD_MAX_DISTINCT_USERS_PER_CARD:
            return self._raise_alert(
                event=event,
                reason="same card used by multiple users in sliding window",
                severity="high",
            )

        if len(ips) >= FRAUD_MAX_DISTINCT_IPS_PER_CARD:
            return self._raise_alert(
                event=event,
                reason="same card used from multiple IPs in sliding window",
                severity="medium",
            )

        return None

    def get_recent_attempt_count(self, card_hash: str, now_ms: int) -> int:
        dq = self.card_attempts.get(card_hash)
        if not dq:
            return 0

        self._evict_old(dq, now_ms)
        return len(dq)

    def _evict_old(self, dq: deque[tuple[int, str, str | None]], now_ms: int) -> None:
        threshold = now_ms - FRAUD_WINDOW_MS
        while dq and dq[0][0] < threshold:
            dq.popleft()

    def _raise_alert(self, event: Event, reason: str, severity: str) -> FraudAlert:
        alert = FraudAlert(
            card_hash=event.card_hash or "",
            timestamp_ms=event.timestamp_ms,
            reason=reason,
            severity=severity,
        )
        self.alerts.append(alert)
        return alert