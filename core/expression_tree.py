"""Expression Tree construction module.

Builds a syntax tree from postfix tokens using a stack, where leaf nodes
represent operand symbols/character ranges and internal nodes represent operators.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.preprocessing import Token, TokenType
from core.validator import RegexValidationError


@dataclass
class ExprNode:
    """Node in a Regular Expression syntax tree."""

    token: Token
    left: ExprNode | None = None
    right: ExprNode | None = None
    node_id: int = 0

    @property
    def label(self) -> str:
        """Human-readable label for visualization and debugging."""
        if self.token.type == TokenType.PLUS:
            return "+"
        return self.token.value

    @property
    def is_leaf(self) -> bool:
        return self.left is None and self.right is None


_UNARY_OPS = {
    TokenType.STAR,
    TokenType.OPTIONAL,
    TokenType.PLUS,
    TokenType.QUANTIFIER,
}

_BINARY_OPS = {
    TokenType.UNION,
    TokenType.CONCAT,
}


def build_expression_tree(postfix_tokens: list[Token]) -> ExprNode:
    """Construct an Expression Tree from a list of postfix Tokens using a stack."""
    if not postfix_tokens:
        raise RegexValidationError("Cannot build expression tree from empty postfix expression.")

    stack: list[ExprNode] = []
    next_id = 0

    for tok in postfix_tokens:
        if tok.type in (TokenType.LITERAL, TokenType.CHAR_RANGE):
            stack.append(ExprNode(token=tok, node_id=next_id))
            next_id += 1
        elif tok.type in _UNARY_OPS:
            if not stack:
                raise RegexValidationError(f"Missing operand for unary operator '{tok.value}'.")
            child = stack.pop()
            stack.append(ExprNode(token=tok, left=child, node_id=next_id))
            next_id += 1
        elif tok.type in _BINARY_OPS:
            if len(stack) < 2:
                raise RegexValidationError(f"Missing operand(s) for binary operator '{tok.value}'.")
            right = stack.pop()
            left = stack.pop()
            stack.append(ExprNode(token=tok, left=left, right=right, node_id=next_id))
            next_id += 1
        else:
            raise RegexValidationError(f"Unsupported token '{tok.value}' in postfix expression.")

    if len(stack) != 1:
        raise RegexValidationError("Invalid expression: leftover operands after building expression tree.")

    return stack[0]
