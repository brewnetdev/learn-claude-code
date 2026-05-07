"""Unit tests for mypackage.utils."""

from __future__ import annotations

import pytest

from mypackage.utils import chunk, clamp, flatten, is_palindrome, truncate


# ---------------------------------------------------------------------------
# chunk
# ---------------------------------------------------------------------------


class TestChunk:
    def test_even_split(self) -> None:
        assert chunk([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]

    def test_uneven_split_leaves_remainder(self) -> None:
        assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]

    def test_size_larger_than_list(self) -> None:
        assert chunk([1, 2], 10) == [[1, 2]]

    def test_empty_list_returns_empty(self) -> None:
        assert chunk([], 3) == []

    def test_size_one_wraps_each_element(self) -> None:
        assert chunk([1, 2, 3], 1) == [[1], [2], [3]]

    def test_invalid_size_raises(self) -> None:
        with pytest.raises(ValueError, match="size must be >= 1"):
            chunk([1, 2, 3], 0)

    def test_works_with_strings(self) -> None:
        assert chunk(["a", "b", "c", "d"], 3) == [["a", "b", "c"], ["d"]]


# ---------------------------------------------------------------------------
# flatten
# ---------------------------------------------------------------------------


class TestFlatten:
    def test_already_flat(self) -> None:
        assert flatten([1, 2, 3]) == [1, 2, 3]

    def test_one_level_nested(self) -> None:
        assert flatten([[1, 2], [3, 4]]) == [1, 2, 3, 4]

    def test_deeply_nested(self) -> None:
        assert flatten([1, [2, [3, [4, [5]]]]]) == [1, 2, 3, 4, 5]

    def test_mixed_depth(self) -> None:
        assert flatten([1, [2, [3, 4]], 5]) == [1, 2, 3, 4, 5]

    def test_empty_list(self) -> None:
        assert flatten([]) == []

    def test_nested_empty_lists(self) -> None:
        assert flatten([[], [[], []]]) == []

    def test_preserves_string_leaves(self) -> None:
        assert flatten([["a", "b"], ["c"]]) == ["a", "b", "c"]


# ---------------------------------------------------------------------------
# clamp
# ---------------------------------------------------------------------------


class TestClamp:
    def test_value_within_range_unchanged(self) -> None:
        assert clamp(5.0, 0.0, 10.0) == 5.0

    def test_value_below_lo_returns_lo(self) -> None:
        assert clamp(-3.0, 0.0, 10.0) == 0.0

    def test_value_above_hi_returns_hi(self) -> None:
        assert clamp(15.0, 0.0, 10.0) == 10.0

    def test_value_equal_to_lo(self) -> None:
        assert clamp(0.0, 0.0, 10.0) == 0.0

    def test_value_equal_to_hi(self) -> None:
        assert clamp(10.0, 0.0, 10.0) == 10.0

    def test_integer_inputs(self) -> None:
        assert clamp(7, 1, 5) == 5

    def test_lo_equals_hi(self) -> None:
        assert clamp(42.0, 3.0, 3.0) == 3.0

    def test_invalid_bounds_raises(self) -> None:
        with pytest.raises(ValueError, match="lo"):
            clamp(5.0, 10.0, 0.0)


# ---------------------------------------------------------------------------
# truncate
# ---------------------------------------------------------------------------


class TestTruncate:
    def test_short_string_unchanged(self) -> None:
        assert truncate("Hi", 10) == "Hi"

    def test_exact_length_unchanged(self) -> None:
        assert truncate("Hello", 5) == "Hello"

    def test_long_string_truncated(self) -> None:
        assert truncate("Hello, World!", 8) == "Hello..."

    def test_custom_suffix(self) -> None:
        assert truncate("Hello, World!", 7, suffix="--") == "Hello--"

    def test_empty_suffix(self) -> None:
        assert truncate("Hello, World!", 5, suffix="") == "Hello"

    def test_empty_string_unchanged(self) -> None:
        assert truncate("", 5) == ""

    def test_max_length_too_small_raises(self) -> None:
        with pytest.raises(ValueError, match="max_length"):
            truncate("Hello", 2, suffix="...")

    def test_unicode_characters(self) -> None:
        result = truncate("café latte", 7)
        assert len(result) == 7
        assert result.endswith("...")


# ---------------------------------------------------------------------------
# is_palindrome
# ---------------------------------------------------------------------------


class TestIsPalindrome:
    def test_simple_palindrome(self) -> None:
        assert is_palindrome("racecar") is True

    def test_non_palindrome(self) -> None:
        assert is_palindrome("hello") is False

    def test_case_insensitive_by_default(self) -> None:
        assert is_palindrome("RaceCar") is True

    def test_phrase_with_spaces(self) -> None:
        assert is_palindrome("A man a plan a canal Panama") is True

    def test_phrase_with_punctuation(self) -> None:
        assert is_palindrome("Was it a car or a cat I saw?") is True

    def test_empty_string_is_palindrome(self) -> None:
        assert is_palindrome("") is True

    def test_single_character(self) -> None:
        assert is_palindrome("a") is True

    def test_case_sensitive_mode(self) -> None:
        assert is_palindrome("RaceCar", case_sensitive=True) is False

    def test_numeric_palindrome(self) -> None:
        assert is_palindrome("12321") is True

    def test_numeric_non_palindrome(self) -> None:
        assert is_palindrome("12345") is False
