"""Clue extraction tests. Pure text, no network."""

from __future__ import annotations

from app.domain.clues import content_tokens, place_name_tokens, search_queries


def test_place_name_is_tried_first() -> None:
    queries = search_queries("my house dey behind the filling station for Tanke")
    assert queries[0] == "Tanke"
    assert len(queries) <= 3


def test_two_word_place_name_stays_together() -> None:
    queries = search_queries("the blue gate after Oja Oba market")
    assert queries[0] == "Oja Oba"


def test_sentence_initial_stopword_is_not_a_place() -> None:
    assert place_name_tokens("The blue gate near Tanke") == ["Tanke"]


def test_filler_words_are_dropped_from_content_tokens() -> None:
    tokens = content_tokens("my house dey behind the filling station for Tanke")
    assert "Tanke" in tokens
    assert "my" not in tokens
    assert "dey" not in tokens


def test_description_without_place_name_still_produces_queries() -> None:
    queries = search_queries("the big mango tree beside the junction")
    assert queries
    assert all(len(query) > 0 for query in queries)
