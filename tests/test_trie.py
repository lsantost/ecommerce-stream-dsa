from ecommerce_stream.data_structures.trie import WeightedTrie


def test_insert_and_suggest_single_prefix():
    trie = WeightedTrie(k=5)

    trie.insert("iphone 15", "p1", 100)

    result = trie.suggest("iph", limit=5)

    assert result == [(100, "p1")]


def test_suggest_returns_ranked_results():
    trie = WeightedTrie(k=5)

    trie.insert("iphone 15", "p1", 100)
    trie.insert("iphone 15 pro", "p2", 180)
    trie.insert("iphone charger", "p3", 90)

    result = trie.suggest("iph", limit=5)

    assert result == [
        (180, "p2"),
        (100, "p1"),
        (90, "p3"),
    ]


def test_suggest_unknown_prefix_returns_empty_list():
    trie = WeightedTrie(k=5)

    trie.insert("iphone 15", "p1", 100)

    result = trie.suggest("gal")

    assert result == []


def test_update_score_changes_ranking():
    trie = WeightedTrie(k=5)

    trie.insert("iphone 15", "p1", 100)
    trie.insert("iphone 15 pro", "p2", 120)

    before = trie.suggest("iph")
    assert before == [(120, "p2"), (100, "p1")]

    trie.update_score("iphone 15", "p1", 200)

    after = trie.suggest("iph")
    assert after == [(200, "p1"), (120, "p2")]


def test_top_k_limit_is_enforced():
    trie = WeightedTrie(k=2)

    trie.insert("iphone 15", "p1", 100)
    trie.insert("iphone 15 pro", "p2", 150)
    trie.insert("iphone charger", "p3", 120)

    result = trie.suggest("iph", limit=5)

    assert result == [(150, "p2"), (120, "p3")]
    assert len(result) == 2


def test_contains_prefix():
    trie = WeightedTrie(k=5)

    trie.insert("iphone 15", "p1", 100)

    assert trie.contains_prefix("iph") is True
    assert trie.contains_prefix("iphone") is True
    assert trie.contains_prefix("gal") is False


def test_update_score_nonexistent_path_does_nothing():
    trie = WeightedTrie(k=5)

    trie.insert("iphone 15", "p1", 100)
    trie.update_score("galaxy s24", "p2", 300)

    result = trie.suggest("iph")
    assert result == [(100, "p1")]