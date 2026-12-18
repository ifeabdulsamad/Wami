"""Deterministic business rules: state machines, tokens, audit records.

Nothing in this package performs I/O, so it can be tested without a database or a
network connection. The API layer calls into it and persists the result.
"""
