"""Preprocessing module for Regular Expressions.

Tokenizes validated expressions, distinguishes binary union (+) from postfix
positive closure (+), and inserts explicit concatenation operators (.).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from core.validator import validate_regex


class TokenType(Enum):
    """Token types produced during regular expression preprocessing."""

    LITERAL = auto()
    CHAR_RANGE = auto()
    LPAREN = auto()
    RPAREN = auto()
    UNION = auto()       # Binary +
    CONCAT = auto()      # Explicit .
    STAR = auto()        # Postfix *
    OPTIONAL = auto()    # Postfix ?
    PLUS = auto()        # Postfix + (positive closure)
    QUANTIFIER = auto()  # Postfix {m} or {m,n}


@dataclass(frozen=True)
class Token:
    """A single lexical token in a regular expression."""

    type: TokenType
    value: str
    min_rep: int | None = None
    max_rep: int | None = None

    def display(self) -> str:
        """Human-readable representation of this token."""
        if self.type == TokenType.PLUS:
            return "⁺"
        return self.value


def expand_char_class(raw_class: str) -> list[str]:
    """Expand a character class like '[a-z]' or '[a-b0-9]' into unique ordered characters."""
    inner = raw_class[1:-1]  # strip [ and ]
    chars: list[str] = []
    seen: set[str] = set()
    i = 0
    n = len(inner)

    while i < n:
        if i + 2 < n and inner[i + 1] == "-":
            start_ord = ord(inner[i])
            end_ord = ord(inner[i + 2])
            for code in range(start_ord, end_ord + 1):
                c = chr(code)
                if c not in seen:
                    seen.add(c)
                    chars.append(c)
            i += 3
        else:
            c = inner[i]
            if c not in seen:
                seen.add(c)
                chars.append(c)
            i += 1

    return chars


def _parse_quantifier_bounds(raw_quant: str) -> tuple[int, int]:
    """Parse '{m}' or '{m,n}' into (min_rep, max_rep)."""
    body = raw_quant[1:-1]
    if "," in body:
        min_s, max_s = body.split(",", 1)
        return int(min_s), int(max_s)
    exact = int(body)
    return exact, exact


def tokenize(expr: str) -> list[Token]:
    """Convert a validated regular expression string into a list of Tokens."""
    validate_regex(expr)
    tokens: list[Token] = []
    n = len(expr)
    i = 0

    while i < n:
        ch = expr[i]

        if ch == "(":
            tokens.append(Token(TokenType.LPAREN, "("))
            i += 1
        elif ch == ")":
            tokens.append(Token(TokenType.RPAREN, ")"))
            i += 1
        elif ch == "[":
            end_idx = expr.index("]", i + 1)
            raw = expr[i : end_idx + 1]
            tokens.append(Token(TokenType.CHAR_RANGE, raw))
            i = end_idx + 1
        elif ch == "{":
            end_idx = expr.index("}", i + 1)
            raw = expr[i : end_idx + 1]
            min_rep, max_rep = _parse_quantifier_bounds(raw)
            tokens.append(Token(TokenType.QUANTIFIER, raw, min_rep=min_rep, max_rep=max_rep))
            i = end_idx + 1
        elif ch == "*":
            tokens.append(Token(TokenType.STAR, "*"))
            i += 1
        elif ch == "?":
            tokens.append(Token(TokenType.OPTIONAL, "?"))
            i += 1
        elif ch == ".":
            tokens.append(Token(TokenType.CONCAT, "."))
            i += 1
        elif ch == "+":
            next_ch = expr[i + 1] if i + 1 < n else None
            if next_ch is None or next_ch in (")", "*", "?", "{", "+", "."):
                tokens.append(Token(TokenType.PLUS, "+"))
            else:
                tokens.append(Token(TokenType.UNION, "+"))
            i += 1
        else:
            # Normalize epsilon alias 'ε' to 'λ'
            symbol = "λ" if ch == "ε" else ch
            tokens.append(Token(TokenType.LITERAL, symbol))
            i += 1

    return tokens


_LEFT_CONCAT_TYPES = {
    TokenType.LITERAL,
    TokenType.CHAR_RANGE,
    TokenType.RPAREN,
    TokenType.STAR,
    TokenType.OPTIONAL,
    TokenType.PLUS,
    TokenType.QUANTIFIER,
}

_RIGHT_CONCAT_TYPES = {
    TokenType.LITERAL,
    TokenType.CHAR_RANGE,
    TokenType.LPAREN,
}


def insert_explicit_concat(tokens: list[Token]) -> list[Token]:
    """Insert explicit CONCAT (.) tokens where implicit concatenation occurs."""
    if not tokens:
        return []

    result: list[Token] = [tokens[0]]
    for curr in tokens[1:]:
        prev = result[-1]
        if prev.type in _LEFT_CONCAT_TYPES and curr.type in _RIGHT_CONCAT_TYPES:
            result.append(Token(TokenType.CONCAT, "."))
        result.append(curr)

    return result


def tokens_to_string(tokens: list[Token]) -> str:
    """Render a list of Tokens back to a readable string."""
    return "".join(tok.display() for tok in tokens)


def preprocess_regex(expr: str) -> tuple[list[Token], str]:
    """Validate, tokenize, and insert explicit concatenation operators.

    Returns:
        (tokens_with_concat, preprocessed_string)
    """
    tokens = tokenize(expr)
    with_concat = insert_explicit_concat(tokens)
    return with_concat, tokens_to_string(with_concat)
