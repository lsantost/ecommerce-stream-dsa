from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TrieNode:
    children: dict[str, "TrieNode"] = field(default_factory=dict)
    is_terminal: bool = False
    product_ids: set[str] = field(default_factory=set)
    top_k: list[tuple[int, str]] = field(default_factory=list)  # (score, product_id)


class WeightedTrie:
    """
    Trie optimized for autocomplete with cached top-k suggestions at each node.

    Design:
    - insert product name by characters
    - keep small top-k list per node
    - support dynamic score updates

    Notes:
    - top_k stores tuples as (score, product_id)
    - ranking is descending by score, then ascending by product_id for stability
    """

    def __init__(self, k: int = 5) -> None:
        if k <= 0:
            raise ValueError("k must be greater than 0")

        self.root = TrieNode()
        self.k = k

    def insert(self, text: str, product_id: str, score: int) -> None:
        """
        Insert a product name into the trie and update top-k rankings
        along the prefix path.
        """
        node = self.root

        for ch in text:
            if ch not in node.children:
                node.children[ch] = TrieNode()
            node = node.children[ch]
            self._upsert_top_k(node, product_id, score)

        node.is_terminal = True
        node.product_ids.add(product_id)

    def suggest(self, prefix: str, limit: int = 5) -> list[tuple[int, str]]:
        """
        Return ranked suggestions for a prefix.
        """
        if limit <= 0:
            return []

        node = self.root
        for ch in prefix:
            if ch not in node.children:
                return []
            node = node.children[ch]

        ranked = sorted(node.top_k, key=lambda x: (-x[0], x[1]))
        return ranked[:limit]

    def update_score(self, text: str, product_id: str, new_score: int) -> None:
        """
        Update the score for a product along the prefix path of its text.
        If the text path does not exist, do nothing.
        """
        node = self.root

        for ch in text:
            if ch not in node.children:
                return
            node = node.children[ch]
            self._upsert_top_k(node, product_id, new_score)

    def contains_prefix(self, prefix: str) -> bool:
        """
        Return True if the trie contains the given prefix path.
        """
        node = self.root
        for ch in prefix:
            if ch not in node.children:
                return False
            node = node.children[ch]
        return True

    def _upsert_top_k(self, node: TrieNode, product_id: str, score: int) -> None:
        """
        Insert or update (score, product_id) in node.top_k, then keep only
        the best k items.
        """
        replaced = False
        updated: list[tuple[int, str]] = []

        for existing_score, existing_product_id in node.top_k:
            if existing_product_id == product_id:
                updated.append((score, product_id))
                replaced = True
            else:
                updated.append((existing_score, existing_product_id))

        if not replaced:
            updated.append((score, product_id))

        updated.sort(key=lambda x: (-x[0], x[1]))
        node.top_k = updated[: self.k]