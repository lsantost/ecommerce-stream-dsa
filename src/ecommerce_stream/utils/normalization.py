import re


def normalize_text(value: str | None) -> str:
    """Normalize free text for indexing and comparison."""
    if not value:
        return ""
    value = value.lower().strip()
    value = re.sub(r"\s+", " ", value)
    return value


def normalize_name(value: str | None) -> str:
    """Normalize product names."""
    return normalize_text(value)


def normalize_category(value: str | None) -> str:
    """Normalize category names."""
    return normalize_text(value)


def normalize_prefix(value: str | None) -> str:
    """Normalize autocomplete prefixes."""
    return normalize_text(value)