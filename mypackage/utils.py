"""General-purpose utility functions for mypackage."""

from __future__ import annotations

from typing import Any, TypeVar

T = TypeVar("T")


def chunk(items: list[T], size: int) -> list[list[T]]:
    """Split *items* into consecutive sub-lists of length *size*.

    The final sub-list may be shorter than *size* if the list does not
    divide evenly.

    Args:
        items: The source list to split.
        size:  Maximum length of each chunk. Must be >= 1.

    Returns:
        A list of sub-lists.

    Raises:
        ValueError: If *size* is less than 1.

    Examples:
        >>> chunk([1, 2, 3, 4, 5], 2)
        [[1, 2], [3, 4], [5]]
        >>> chunk([], 3)
        []
    """
    if size < 1:
        raise ValueError(f"size must be >= 1, got {size!r}")
    return [items[i : i + size] for i in range(0, len(items), size)]


def flatten(nested: list[Any]) -> list[Any]:
    """Recursively flatten an arbitrarily nested list into a 1-D list.

    Args:
        nested: A (possibly nested) list of values.

    Returns:
        A flat list containing all leaf values in depth-first order.

    Examples:
        >>> flatten([1, [2, [3, 4]], 5])
        [1, 2, 3, 4, 5]
        >>> flatten([])
        []
    """
    result: list[Any] = []
    for item in nested:
        if isinstance(item, list):
            result.extend(flatten(item))
        else:
            result.append(item)
    return result


def clamp(value: float, lo: float, hi: float) -> float:
    """Constrain *value* to the closed interval [*lo*, *hi*].

    Args:
        value: The number to clamp.
        lo:    Lower bound (inclusive).
        hi:    Upper bound (inclusive).

    Returns:
        *value* if it is already in range, otherwise *lo* or *hi*.

    Raises:
        ValueError: If *lo* > *hi*.

    Examples:
        >>> clamp(5.0, 0.0, 10.0)
        5.0
        >>> clamp(-3.0, 0.0, 10.0)
        0.0
        >>> clamp(15.0, 0.0, 10.0)
        10.0
    """
    if lo > hi:
        raise ValueError(f"lo ({lo!r}) must be <= hi ({hi!r})")
    return max(lo, min(value, hi))


def truncate(text: str, max_length: int, suffix: str = "...") -> str:
    """Shorten *text* to at most *max_length* characters.

    If *text* is already within *max_length*, it is returned unchanged.
    Otherwise the string is cut and *suffix* is appended so that the
    total length equals *max_length*.

    Args:
        text:       The string to (potentially) shorten.
        max_length: Maximum number of characters in the result.
        suffix:     Appended when truncation occurs. Defaults to ``"..."``.

    Returns:
        The original string, or a truncated version ending with *suffix*.

    Raises:
        ValueError: If *max_length* < len(*suffix*).

    Examples:
        >>> truncate("Hello, World!", 8)
        'Hello...'
        >>> truncate("Hi", 10)
        'Hi'
    """
    if max_length < len(suffix):
        raise ValueError(
            f"max_length ({max_length!r}) must be >= len(suffix) ({len(suffix)!r})"
        )
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def is_palindrome(text: str, *, case_sensitive: bool = False) -> bool:
    """Return *True* if *text* reads the same forwards and backwards.

    Non-alphanumeric characters are ignored so that phrases like
    ``"A man a plan a canal Panama"`` are correctly identified.

    Args:
        text:           The string to test.
        case_sensitive: When *True*, case must also match. Defaults to
                        *False* (case-insensitive comparison).

    Returns:
        ``True`` if *text* is a palindrome, ``False`` otherwise.

    Examples:
        >>> is_palindrome("racecar")
        True
        >>> is_palindrome("A man a plan a canal Panama")
        True
        >>> is_palindrome("hello")
        False
    """
    cleaned = "".join(ch for ch in text if ch.isalnum())
    if not case_sensitive:
        cleaned = cleaned.lower()
    return cleaned == cleaned[::-1]
