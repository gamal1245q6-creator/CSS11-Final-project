"""Input validation module for Regular Expressions.

Validates syntax, balanced parentheses, operator placement, character ranges,
and quantifier bounds according to the automated regex-to-NFA framework.
"""

from __future__ import annotations

from dataclasses import dataclass


class RegexValidationError(ValueError):
    """Raised when a regular expression contains invalid syntax."""

    def __init__(self, message: str, position: int | None = None) -> None:
        self.position = position
        full_msg = f"{message} (at index {position})" if position is not None else message
        super().__init__(full_msg)


@dataclass(frozen=True)
class ValidationResult:
    """Result of validating a regular expression."""

    is_valid: bool
    expression: str
    error_message: str | None = None


UNSUPPORTED_META = {
    "|": "Unsupported operator '|'. Use '+' for union.",
    "^": "Unsupported anchor/operator '^'.",
    "$": "Unsupported anchor/operator '$'.",
    "\\": "Escape sequences with '\\' are not supported in this grammar.",
}


def _validate_char_class(expr: str, start_idx: int) -> int:
    """Validate a character class `[...]` starting at `start_idx`.

    Returns the index of the closing `]`.
    """
    n = len(expr)
    i = start_idx + 1
    if i >= n:
        raise RegexValidationError("Unclosed character class '['", start_idx)
    if expr[i] == "]":
        raise RegexValidationError("Empty character class '[]' is not allowed", start_idx)

    while i < n and expr[i] != "]":
        ch = expr[i]
        if ch == "[":
            raise RegexValidationError("Nested '[' inside character class is not allowed", i)
        if ch.isspace():
            raise RegexValidationError("Whitespace is not allowed inside character class", i)
        if ch == "-":
            raise RegexValidationError("Incomplete character range '-' in character class", i)

        # Check if this starts a range x-y
        if i + 1 < n and expr[i + 1] == "-":
            if i + 2 >= n or expr[i + 2] == "]":
                raise RegexValidationError("Incomplete character range in character class", i + 1)
            end_ch = expr[i + 2]
            if end_ch == "[":
                raise RegexValidationError("Invalid range bound '[' in character class", i + 2)
            if ord(ch) > ord(end_ch):
                raise RegexValidationError(
                    f"Invalid character range '[{ch}-{end_ch}]': "
                    f"start '{ch}' (ASCII {ord(ch)}) > end '{end_ch}' (ASCII {ord(end_ch)})",
                    i,
                )
            i += 3
        else:
            i += 1

    if i >= n or expr[i] != "]":
        raise RegexValidationError("Unclosed character class '['", start_idx)

    return i


def _validate_quantifier(expr: str, start_idx: int) -> int:
    """Validate a quantifier `{m}` or `{m,n}` starting at `start_idx`.

    Returns the index of the closing `}`.
    """
    n = len(expr)
    close_idx = expr.find("}", start_idx + 1)
    if close_idx == -1:
        raise RegexValidationError("Unclosed quantifier '{'", start_idx)

    body = expr[start_idx + 1 : close_idx]
    if not body:
        raise RegexValidationError("Empty quantifier '{}' is not allowed", start_idx)

    if "," in body:
        parts = body.split(",")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise RegexValidationError(
                f"Invalid quantifier '{{{body}}}': expected '{{m,n}}' with both bounds",
                start_idx,
            )
        if not (parts[0].isdigit() and parts[1].isdigit()):
            raise RegexValidationError(
                f"Invalid quantifier '{{{body}}}': bounds must be non-negative integers",
                start_idx,
            )
        min_rep = int(parts[0])
        max_rep = int(parts[1])
        if min_rep > max_rep:
            raise RegexValidationError(
                f"Invalid quantifier '{{{min_rep},{max_rep}}}': minimum ({min_rep}) > maximum ({max_rep})",
                start_idx,
            )
        if max_rep == 0:
            raise RegexValidationError(
                f"Invalid quantifier '{{{min_rep},{max_rep}}}': maximum repetitions must be at least 1",
                start_idx,
            )
    else:
        if not body.isdigit():
            raise RegexValidationError(
                f"Invalid quantifier '{{{body}}}': bound must be a non-negative integer",
                start_idx,
            )
        exact = int(body)
        if exact == 0:
            raise RegexValidationError(
                "Invalid quantifier '{0}': repetition count must be at least 1",
                start_idx,
            )

    return close_idx


def validate_regex(expr: str) -> str:
    """Validate a regular expression string and return it if valid.

    Raises RegexValidationError on any syntax error.
    """
    if not isinstance(expr, str) or not expr.strip():
        raise RegexValidationError("Regular expression cannot be empty.")

    n = len(expr)
    paren_stack: list[int] = []
    # prev_kind tracks what preceded the current token:
    # 'START', 'LPAREN', 'BINARY_OP', 'OPERAND', 'POSTFIX'
    prev_kind = "START"
    i = 0

    while i < n:
        ch = expr[i]

        if ch.isspace():
            raise RegexValidationError("Whitespace is not allowed in the regular expression", i)

        if ch in UNSUPPORTED_META:
            raise RegexValidationError(UNSUPPORTED_META[ch], i)

        if ch == "(":
            paren_stack.append(i)
            prev_kind = "LPAREN"
            i += 1
            continue

        if ch == ")":
            if not paren_stack:
                raise RegexValidationError("Unmatched closing parenthesis ')'", i)
            if prev_kind == "LPAREN":
                raise RegexValidationError("Empty parentheses '()' are not allowed", i - 1)
            if prev_kind == "BINARY_OP":
                raise RegexValidationError("Missing right operand before ')'", i)
            paren_stack.pop()
            prev_kind = "OPERAND"
            i += 1
            continue

        if ch == "[":
            end_idx = _validate_char_class(expr, i)
            prev_kind = "OPERAND"
            i = end_idx + 1
            continue

        if ch == "]":
            raise RegexValidationError("Unmatched closing bracket ']'", i)

        if ch == "{":
            if prev_kind not in ("OPERAND", "POSTFIX"):
                raise RegexValidationError("Quantifier '{...}' is missing a preceding operand", i)
            end_idx = _validate_quantifier(expr, i)
            prev_kind = "POSTFIX"
            i = end_idx + 1
            continue

        if ch == "}":
            raise RegexValidationError("Unmatched closing brace '}'", i)

        if ch in ("*", "?"):
            if prev_kind not in ("OPERAND", "POSTFIX"):
                raise RegexValidationError(f"Unary operator '{ch}' is missing a preceding operand", i)
            prev_kind = "POSTFIX"
            i += 1
            continue

        if ch == ".":
            if prev_kind not in ("OPERAND", "POSTFIX"):
                raise RegexValidationError("Concatenation operator '.' is missing a left operand", i)
            prev_kind = "BINARY_OP"
            i += 1
            continue

        if ch == "+":
            if prev_kind not in ("OPERAND", "POSTFIX"):
                raise RegexValidationError("Operator '+' is missing a left operand", i)
            # Determine if '+' is postfix positive closure or binary union:
            # It is postfix positive closure if at EOF or followed by ')', '*', '?', '{', '+', or '.'
            next_ch = expr[i + 1] if i + 1 < n else None
            if next_ch is None or next_ch in (")", "*", "?", "{", "+", "."):
                prev_kind = "POSTFIX"
            else:
                prev_kind = "BINARY_OP"
            i += 1
            continue

        # Any other printable character is a literal symbol (including λ / ε)
        if not ch.isprintable():
            raise RegexValidationError("Non-printable character is not allowed", i)

        prev_kind = "OPERAND"
        i += 1

    if paren_stack:
        raise RegexValidationError("Unclosed opening parenthesis '('", paren_stack[-1])

    if prev_kind == "BINARY_OP":
        raise RegexValidationError("Expression ends with a binary operator missing its right operand", n - 1)

    return expr


def safe_validate_regex(expr: str) -> ValidationResult:
    """Validate a regular expression without raising an exception."""
    try:
        validated = validate_regex(expr)
        return ValidationResult(is_valid=True, expression=validated)
    except RegexValidationError as exc:
        return ValidationResult(is_valid=False, expression=expr, error_message=str(exc))
