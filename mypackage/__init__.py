"""mypackage — a small collection of general-purpose utilities.

Exported symbols
----------------
- ``chunk``        : split a list into fixed-size chunks
- ``flatten``      : recursively flatten a nested list
- ``clamp``        : constrain a number within [lo, hi]
- ``truncate``     : shorten a string to a maximum length
- ``is_palindrome``: test whether a string reads the same forwards and back
"""

from mypackage.utils import (
    chunk,
    clamp,
    flatten,
    is_palindrome,
    truncate,
)

__all__: list[str] = [
    "chunk",
    "clamp",
    "flatten",
    "is_palindrome",
    "truncate",
]

__version__: str = "0.1.0"
__author__: str = "learn-claude-code"
