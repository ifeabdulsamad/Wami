"""Deterministic clue extraction from an informal location description.

No model, no guessing: this only splits the sentence and decides which words are worth
asking a map about. Nigerian descriptions rarely look like addresses ("my house dey
behind the filling station for Tanke"), and sending the whole sentence to a geocoder
returns nothing. Asking about the place name first is what makes the search work.

The output is an ordered list of queries to try. The first one that returns results wins.
"""

from __future__ import annotations

import re

# Words that carry no location information on their own. Deliberately short and readable:
# this list is a product decision, not a linguistics project.
STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "after", "am", "an", "and", "are", "at", "be", "behind", "beside", "between",
        "by", "close", "come", "dey", "don", "door", "enter", "for", "from", "front", "go",
        "house", "i", "im", "in", "inside", "is", "it", "just", "me", "my", "na", "near",
        "next", "no", "of", "off", "on", "opposite", "our", "out", "past", "right", "road",
        "side", "that", "the", "then", "there", "this", "to", "turn", "us", "we", "when",
        "you", "your",
    }
)

_TOKEN_PATTERN = re.compile(r"[A-Za-z\u0180-\u024F\u1E00-\u1EFF']+")


def tokens(description: str) -> list[str]:
    """Split a description into word tokens, keeping non ASCII letters for Yoruba and Hausa."""
    return _TOKEN_PATTERN.findall(description)


def place_name_tokens(description: str) -> list[str]:
    """Capitalised words that look like a place name.

    A capital in the middle of a sentence is a strong signal in Nigerian descriptions
    ("for Tanke", "after Oja Oba"). The first word is skipped when it is a stopword, so
    "The blue gate" does not turn into a query for "The".
    """
    words = tokens(description)
    capitals: list[str] = []
    for index, word in enumerate(words):
        if index == 0 and word.lower() in STOPWORDS:
            continue
        if word[0].isupper() and word.lower() not in STOPWORDS:
            capitals.append(word)
    return capitals


def content_tokens(description: str) -> list[str]:
    """Every word that is not filler, in the order the customer said it."""
    return [word for word in tokens(description) if word.lower() not in STOPWORDS]


def search_queries(description: str, limit: int = 3) -> list[str]:
    """Ordered queries to try, most specific and most likely first."""
    candidates: list[str] = []

    capitals = place_name_tokens(description)
    if capitals:
        candidates.append(" ".join(capitals))

    content = content_tokens(description)
    if content:
        candidates.append(" ".join(content))

    candidates.append(description.strip())

    queries: list[str] = []
    for candidate in candidates:
        cleaned = " ".join(candidate.split())
        if cleaned and cleaned not in queries:
            queries.append(cleaned)
    return queries[:limit]
