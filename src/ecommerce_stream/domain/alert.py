from dataclasses import dataclass


@dataclass(slots=True)
class FraudAlert:
    card_hash: str
    timestamp_ms: int
    reason: str
    severity: str