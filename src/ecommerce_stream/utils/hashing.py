import hashlib


def stable_hash(value: str, seed: int = 0) -> int:
    """
    Stable hash function for reproducible hashing across runs.
    Useful for Bloom Filter, Count-Min Sketch, and Cuckoo Hashing.
    """
    raw = f"{seed}:{value}".encode("utf-8")
    digest = hashlib.blake2b(raw, digest_size=8).digest()
    return int.from_bytes(digest, "big", signed=False)