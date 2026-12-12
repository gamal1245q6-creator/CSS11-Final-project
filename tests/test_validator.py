"""Unit tests for the Regular Expression validator."""

import pytest

from core.validator import RegexValidationError, safe_validate_regex, validate_regex


@pytest.mark.parametrize(
    "expr",
    [
        "a",
        "ab",
        "a+b",
        "a*",
        "a?",
        "a+",
        "(a+b)c",
        "(a+b)*",
        "a{2,3}",
        "[a-c]",
        "(a+b)*(a?b?c)",
        "[a-b]{2,3}",
        "(aa*+bb*)*",
        "(a+)(b+)",
        "a++b",
        "a+*",
        "λ",
    ],
)
def test_valid_expressions(expr: str) -> None:
    assert validate_regex(expr) == expr
    res = safe_validate_regex(expr)
    assert res.is_valid is True
    assert res.error_message is None


@pytest.mark.parametrize(
    "expr",
    [
        "",
        "   ",
        "a b",
        "()",
        "(a+b",
        "a+b)",
        "*a",
        "?a",
        "+a",
        "a.+b",
    ],
)
def test_basic_invalid_expressions(expr: str) -> None:
    with pytest.raises(RegexValidationError):
        validate_regex(expr)


@pytest.mark.parametrize(
    "expr",
    [
        "(",
        ")",
        "((a)",
        "a)",
        "(*a)",
        "(+a)",
        "a.",
        ".a",
        "a|b",
        "[z-a]",
        "[]",
        "[a-z",
        "a-z]",
        "[-a]",
        "[a-]",
        "[[a-z]]",
        "a{3,2}",
        "a{2,}",
        "a{,3}",
        "a{}",
        "a{0}",
        "a{0,0}",
        "a{abc}",
        "{2,3}",
        "a}",
    ],
)
def test_invalid_syntax_cases(expr: str) -> None:
    res = safe_validate_regex(expr)
    assert res.is_valid is False
    assert res.error_message is not None
