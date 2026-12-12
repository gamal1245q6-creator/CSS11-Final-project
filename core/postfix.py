"""Infix-to-Postfix conversion module using the Shunting-Yard algorithm."""

from __future__ import annotations

from core.preprocessing import Token, TokenType, tokens_to_string
from core.validator import RegexValidationError

_PRECEDENCE: dict[TokenType, int] = {
    TokenType.UNION: 1,
    TokenType.CONCAT: 2,
    TokenType.STAR: 3,
    TokenType.OPTIONAL: 3,
    TokenType.PLUS: 3,
    TokenType.QUANTIFIER: 3,
}


def infix_to_postfix(tokens: list[Token]) -> tuple[list[Token], str]:
    """Convert an infix token list (with explicit concatenation) to postfix.

    Returns:
        (postfix_tokens, postfix_string)
    """
    output: list[Token] = []
    op_stack: list[Token] = []

    for tok in tokens:
        if tok.type in (TokenType.LITERAL, TokenType.CHAR_RANGE):
            output.append(tok)
        elif tok.type == TokenType.LPAREN:
            op_stack.append(tok)
        elif tok.type == TokenType.RPAREN:
            while op_stack and op_stack[-1].type != TokenType.LPAREN:
                output.append(op_stack.pop())
            if not op_stack or op_stack[-1].type != TokenType.LPAREN:
                raise RegexValidationError("Mismatched parentheses during postfix conversion.")
            op_stack.pop()  # discard LPAREN
        elif tok.type in _PRECEDENCE:
            curr_prec = _PRECEDENCE[tok.type]
            while (
                op_stack
                and op_stack[-1].type in _PRECEDENCE
                and _PRECEDENCE[op_stack[-1].type] >= curr_prec
            ):
                output.append(op_stack.pop())
            op_stack.append(tok)
        else:
            raise RegexValidationError(f"Unexpected token '{tok.value}' during postfix conversion.")

    while op_stack:
        top = op_stack.pop()
        if top.type in (TokenType.LPAREN, TokenType.RPAREN):
            raise RegexValidationError("Unbalanced parentheses during postfix conversion.")
        output.append(top)

    return output, tokens_to_string(output)
