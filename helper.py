"""
helper.py — General-purpose utilities for the learn-claude-code harness.

Provides four groups of helpers that come up constantly when building
agent harnesses:

    1. File I/O      – safe read/write/append for text and JSON files.
    2. Logging       – a pre-configured logger with timestamps and colour.
    3. String utils  – truncation, slug generation, token estimation.
    4. Dict/JSON     – deep-merge, pretty-print, safe round-trip helpers.

Usage
-----
    from helper import read_file, get_logger, truncate, deep_merge

    log = get_logger("s01")
    content = read_file("skills/some_skill.md")
    log.info("Loaded %d chars", len(content))

All functions are pure (no side effects beyond file I/O) and do not
import any third-party packages — only the Python standard library.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
import textwrap
import time
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# 1. FILE I/O
# ---------------------------------------------------------------------------

def read_file(path: str | Path, encoding: str = "utf-8") -> str:
    """Read an entire text file and return its contents as a string.

    Args:
        path:     Absolute or relative path to the file.
        encoding: Character encoding (default: utf-8).

    Returns:
        The full text of the file.

    Raises:
        FileNotFoundError: If *path* does not exist.
        OSError:           On other I/O errors.

    Example:
        >>> text = read_file("skills/bash.md")
    """
    return Path(path).read_text(encoding=encoding)


def write_file(path: str | Path, content: str, encoding: str = "utf-8") -> None:
    """Write *content* to *path*, creating parent directories as needed.

    Always overwrites the existing file (use :func:`append_file` to add).

    Args:
        path:     Destination file path.
        content:  Text to write.
        encoding: Character encoding (default: utf-8).

    Example:
        >>> write_file("test_output/result.txt", "done")
    """
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding=encoding)


def append_file(path: str | Path, content: str, encoding: str = "utf-8") -> None:
    """Append *content* to *path*, creating the file if it does not exist.

    A newline is automatically inserted between the existing content and the
    new content when the file is non-empty.

    Args:
        path:     Target file path.
        content:  Text to append.
        encoding: Character encoding (default: utf-8).

    Example:
        >>> append_file("test_output/log.txt", "step complete")
    """
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    existing = dest.read_text(encoding=encoding) if dest.exists() else ""
    separator = "\n" if existing and not existing.endswith("\n") else ""
    dest.write_text(existing + separator + content, encoding=encoding)


def read_json(path: str | Path, encoding: str = "utf-8") -> Any:
    """Parse a JSON file and return the decoded Python object.

    Args:
        path:     Path to the ``.json`` file.
        encoding: Character encoding (default: utf-8).

    Returns:
        The decoded Python value (dict, list, str, …).

    Raises:
        FileNotFoundError: If *path* does not exist.
        json.JSONDecodeError: If the file is not valid JSON.

    Example:
        >>> config = read_json("config.json")
    """
    return json.loads(Path(path).read_text(encoding=encoding))


def write_json(
    path: str | Path,
    data: Any,
    *,
    indent: int = 2,
    encoding: str = "utf-8",
) -> None:
    """Serialise *data* to a pretty-printed JSON file.

    Parent directories are created automatically.

    Args:
        path:     Destination file path.
        data:     Any JSON-serialisable Python object.
        indent:   Indentation width in the output (default: 2).
        encoding: Character encoding (default: utf-8).

    Example:
        >>> write_json("test_output/tasks.json", {"status": "done"})
    """
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=indent, ensure_ascii=False) + "\n", encoding=encoding)


def list_files(
    directory: str | Path,
    pattern: str = "*",
    recursive: bool = False,
) -> list[Path]:
    """Return a sorted list of files matching *pattern* inside *directory*.

    Args:
        directory: Root directory to search.
        pattern:   Glob pattern applied to file names (default: ``"*"``).
        recursive: If ``True``, search subdirectories as well.

    Returns:
        Sorted list of :class:`pathlib.Path` objects (files only).

    Example:
        >>> md_files = list_files("docs/en", pattern="*.md")
    """
    root = Path(directory)
    glob = root.rglob if recursive else root.glob
    return sorted(p for p in glob(pattern) if p.is_file())


# ---------------------------------------------------------------------------
# 2. LOGGING
# ---------------------------------------------------------------------------

# ANSI colour codes – gracefully degrade to plain text on non-TTY streams.
_COLOURS: dict[int, str] = {
    logging.DEBUG:    "\033[36m",   # cyan
    logging.INFO:     "\033[32m",   # green
    logging.WARNING:  "\033[33m",   # yellow
    logging.ERROR:    "\033[31m",   # red
    logging.CRITICAL: "\033[35m",   # magenta
}
_RESET = "\033[0m"


class _ColourFormatter(logging.Formatter):
    """A log formatter that adds ANSI colours to the level name on TTYs."""

    _FMT = "%(asctime)s [%(levelname)-8s] %(name)s — %(message)s"
    _DATE_FMT = "%Y-%m-%d %H:%M:%S"

    def __init__(self, use_colour: bool = True) -> None:
        super().__init__(fmt=self._FMT, datefmt=self._DATE_FMT)
        self._use_colour = use_colour

    def format(self, record: logging.LogRecord) -> str:  # noqa: A003
        formatted = super().format(record)
        if self._use_colour:
            colour = _COLOURS.get(record.levelno, "")
            formatted = formatted.replace(
                record.levelname,
                f"{colour}{record.levelname}{_RESET}",
                1,
            )
        return formatted


def get_logger(name: str, level: int = logging.DEBUG) -> logging.Logger:
    """Return a named logger with a coloured, timestamped console handler.

    Calling :func:`get_logger` multiple times with the same *name* returns
    the same logger object without adding duplicate handlers.

    Args:
        name:  Logger name — typically the session module (e.g. ``"s04"``).
        level: Minimum severity level to display (default: ``DEBUG``).

    Returns:
        A configured :class:`logging.Logger` instance.

    Example:
        >>> log = get_logger("s07")
        >>> log.info("Task graph loaded with %d nodes", 5)
        2025-01-15 12:00:00 [INFO    ] s07 — Task graph loaded with 5 nodes
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger  # already configured — avoid duplicate handlers

    logger.setLevel(level)
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    use_colour = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
    handler.setFormatter(_ColourFormatter(use_colour=use_colour))
    logger.addHandler(handler)
    logger.propagate = False  # prevent double-printing via the root logger
    return logger


# ---------------------------------------------------------------------------
# 3. STRING UTILITIES
# ---------------------------------------------------------------------------

def truncate(text: str, max_chars: int = 500, suffix: str = "…") -> str:
    """Shorten *text* to at most *max_chars* characters.

    If truncation occurs, *suffix* is appended (and counted toward the limit).

    Args:
        text:      Input string.
        max_chars: Maximum allowed length including *suffix* (default: 500).
        suffix:    Appended when text is cut (default: ``"…"``).

    Returns:
        The original string if it fits, otherwise a truncated version.

    Example:
        >>> truncate("hello world", max_chars=8)
        'hello w…'
    """
    if len(text) <= max_chars:
        return text
    cut = max_chars - len(suffix)
    return text[:max(0, cut)] + suffix


def slugify(text: str) -> str:
    """Convert *text* to a filesystem/URL-safe lowercase slug.

    Non-alphanumeric characters are replaced by hyphens; consecutive hyphens
    are collapsed; leading/trailing hyphens are stripped.

    Args:
        text: Input string (e.g. a task title or file label).

    Returns:
        A lowercase slug suitable for file names or identifiers.

    Example:
        >>> slugify("Context  Compaction — Phase 3!")
        'context-compaction-phase-3'
    """
    slug = text.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug


def indent_block(text: str, spaces: int = 4) -> str:
    """Indent every line of *text* by *spaces* spaces.

    Useful when embedding multi-line strings inside structured output.

    Args:
        text:   Multi-line input string.
        spaces: Number of leading spaces per line (default: 4).

    Returns:
        Re-indented string.

    Example:
        >>> print(indent_block("line one\\nline two"))
            line one
            line two
    """
    return textwrap.indent(text, " " * spaces)


def estimate_tokens(text: str) -> int:
    """Rough estimate of the number of LLM tokens in *text*.

    Uses the rule-of-thumb that one token ≈ 4 characters for English prose,
    which is accurate within ~20 % for most natural-language and code inputs.
    Not a substitute for a real tokenizer, but fast and dependency-free.

    Args:
        text: Any string.

    Returns:
        Estimated token count (integer ≥ 0).

    Example:
        >>> estimate_tokens("Hello, world!")
        3
    """
    return max(0, len(text) // 4)


def wrap_text(text: str, width: int = 80) -> str:
    """Hard-wrap *text* to *width* characters per line, preserving paragraphs.

    Blank lines (paragraph separators) are kept intact so that structured
    documents (Markdown, SKILL files, etc.) remain readable.

    Args:
        text:  Input string.
        width: Maximum line width in characters (default: 80).

    Returns:
        Wrapped string.
    """
    paragraphs = re.split(r"\n{2,}", text)
    wrapped = []
    for para in paragraphs:
        if para.strip():
            wrapped.append(textwrap.fill(para, width=width))
        else:
            wrapped.append("")
    return "\n\n".join(wrapped)


# ---------------------------------------------------------------------------
# 4. DICT / JSON UTILITIES
# ---------------------------------------------------------------------------

def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge *override* into a copy of *base*.

    For keys present in both dicts:
    - If both values are dicts, they are merged recursively.
    - Otherwise, the value from *override* wins.

    Neither input dict is mutated.

    Args:
        base:     The starting dictionary (lower priority).
        override: Values to apply on top of *base* (higher priority).

    Returns:
        A new merged dictionary.

    Example:
        >>> deep_merge({"a": 1, "b": {"x": 10}}, {"b": {"y": 20}, "c": 3})
        {'a': 1, 'b': {'x': 10, 'y': 20}, 'c': 3}
    """
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def pretty_json(data: Any, indent: int = 2) -> str:
    """Serialise *data* to a human-readable JSON string.

    Args:
        data:   Any JSON-serialisable Python object.
        indent: Indentation width (default: 2).

    Returns:
        Formatted JSON string (no trailing newline).

    Example:
        >>> print(pretty_json({"status": "ok", "count": 3}))
        {
          "status": "ok",
          "count": 3
        }
    """
    return json.dumps(data, indent=indent, ensure_ascii=False)


def safe_json_loads(text: str, default: Any = None) -> Any:
    """Attempt to parse *text* as JSON; return *default* on any error.

    Handy when consuming LLM output that *should* be JSON but occasionally
    is not (e.g. wrapped in a code fence or containing a stray comment).

    Args:
        text:    The string to parse.
        default: Value returned on parse failure (default: ``None``).

    Returns:
        Parsed Python object, or *default*.

    Example:
        >>> safe_json_loads('{"ok": true}')
        {'ok': True}
        >>> safe_json_loads("not json at all", default={})
        {}
    """
    # Strip common LLM decoration: ```json ... ``` fences.
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        return default


# ---------------------------------------------------------------------------
# 5. TIMING UTILITY
# ---------------------------------------------------------------------------

class Timer:
    """A simple context-manager / manual stopwatch for timing code blocks.

    Usage as a context manager::

        with Timer("loading skills") as t:
            content = read_file("skills/bash.md")
        print(t.elapsed_ms, "ms")

    Usage manually::

        t = Timer("agent loop")
        t.start()
        run_agent()
        print(t.stop())  # "agent loop took 1234.5 ms"
    """

    def __init__(self, label: str = "block") -> None:
        self.label = label
        self._start: float | None = None
        self.elapsed_ms: float = 0.0

    def start(self) -> "Timer":
        """Start (or restart) the timer."""
        self._start = time.perf_counter()
        return self

    def stop(self) -> str:
        """Stop the timer and return a human-readable summary string."""
        if self._start is None:
            return f"{self.label}: timer was never started"
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
        self._start = None
        return f"{self.label} took {self.elapsed_ms:.1f} ms"

    def __enter__(self) -> "Timer":
        return self.start()

    def __exit__(self, *_: object) -> None:
        self.stop()

    def __repr__(self) -> str:
        return f"Timer(label={self.label!r}, elapsed_ms={self.elapsed_ms:.1f})"


# ---------------------------------------------------------------------------
# Quick smoke-test  (python helper.py)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    log = get_logger("helper")

    log.info("=== File I/O ===")
    write_file("/tmp/_helper_test.txt", "hello from helper.py")
    assert read_file("/tmp/_helper_test.txt") == "hello from helper.py"
    append_file("/tmp/_helper_test.txt", "second line")
    lines = read_file("/tmp/_helper_test.txt").splitlines()
    assert lines == ["hello from helper.py", "second line"], lines
    write_json("/tmp/_helper_test.json", {"status": "ok", "count": 42})
    assert read_json("/tmp/_helper_test.json") == {"status": "ok", "count": 42}
    log.info("File I/O  ✓")

    log.info("=== String utilities ===")
    assert truncate("hello world", max_chars=8) == "hello w…"
    assert slugify("Context  Compaction — Phase 3!") == "context-compaction-phase-3"
    assert estimate_tokens("a" * 400) == 100
    assert safe_json_loads('```json\n{"ok": true}\n```') == {"ok": True}
    assert safe_json_loads("bad json", default={}) == {}
    log.info("String utils  ✓")

    log.info("=== Dict utilities ===")
    merged = deep_merge({"a": 1, "b": {"x": 10}}, {"b": {"y": 20}, "c": 3})
    assert merged == {"a": 1, "b": {"x": 10, "y": 20}, "c": 3}, merged
    log.info("Dict utils  ✓")

    log.info("=== Timer ===")
    with Timer("sleep test") as t:
        time.sleep(0.05)
    assert 40 < t.elapsed_ms < 500, t.elapsed_ms
    log.info("Timer  ✓  (%s)", t)

    log.info("All checks passed ✓")
