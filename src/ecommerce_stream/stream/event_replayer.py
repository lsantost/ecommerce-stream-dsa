from __future__ import annotations

import time
from typing import Iterable

from ecommerce_stream.domain.events import Event
from ecommerce_stream.services.stream_router import StreamRouter


class EventReplayer:
    """
    Replay events through the central StreamRouter.

    Features:
    - process any iterable of Event objects
    - optional sleep between events for live demos
    - optional limit for partial replay
    """

    def __init__(
        self,
        events_iterable: Iterable[Event],
        router: StreamRouter,
        sleep_seconds: float = 0.0,
    ) -> None:
        if sleep_seconds < 0:
            raise ValueError("sleep_seconds cannot be negative")

        self.events_iterable = events_iterable
        self.router = router
        self.sleep_seconds = sleep_seconds

    def run(self, limit: int | None = None) -> int:
        """
        Replay events through the router.

        Returns:
            number of processed events
        """
        processed = 0

        for event in self.events_iterable:
            self.router.process_event(event)
            processed += 1

            if self.sleep_seconds > 0:
                time.sleep(self.sleep_seconds)

            if limit is not None and processed >= limit:
                break

        return processed