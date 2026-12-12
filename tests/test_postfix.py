"""Unit tests for preprocessing, postfix conversion, and expression tree construction."""

from core.expression_tree import build_expression_tree
from core.postfix import infix_to_postfix
from core.preprocessing import TokenType, expand_char_class, preprocess_regex


def test_explicit_concatenation_and_postfix_simple() -> None:
    tokens, concat_str = preprocess_regex("ab")
    assert concat_str == "a.b"
    postfix_tokens, postfix_str = infix_to_postfix(tokens)
    assert postfix_str == "ab."
    tree = build_expression_tree(postfix_tokens)
    assert tree.token.type == TokenType.CONCAT
    assert tree.left is not None and tree.left.label == "a"
    assert tree.right is not None and tree.right.label == "b"


def test_distinguish_union_and_positive_closure() -> None:
    # Binary union
    tokens_u, concat_u = preprocess_regex("a+b")
    assert concat_u == "a+b"
    _, post_u = infix_to_postfix(tokens_u)
    assert post_u == "ab+"

    # Postfix positive closure
    tokens_p, concat_p = preprocess_regex("a+")
    assert concat_p == "a⁺"
    post_tokens_p, post_p = infix_to_postfix(tokens_p)
    assert post_p == "a⁺"
    tree_p = build_expression_tree(post_tokens_p)
    assert tree_p.token.type == TokenType.PLUS
    assert tree_p.left is not None and tree_p.left.label == "a"

    # Mixed: a++b -> a⁺ + b
    tokens_m, concat_m = preprocess_regex("a++b")
    assert concat_m == "a⁺+b"
    _, post_m = infix_to_postfix(tokens_m)
    assert post_m == "a⁺b+"


def test_precedence_concat_over_union() -> None:
    tokens, concat_str = preprocess_regex("ab+cd")
    assert concat_str == "a.b+c.d"
    _, postfix_str = infix_to_postfix(tokens)
    assert postfix_str == "ab.cd.+"


def test_paper_example_1_preprocessing_and_postfix() -> None:
    tokens, concat_str = preprocess_regex("(a+b)*(a?b?c)")
    assert concat_str == "(a+b)*.(a?.b?.c)"
    post_tokens, postfix_str = infix_to_postfix(tokens)
    assert postfix_str == "ab+*a?b?.c.."
    tree = build_expression_tree(post_tokens)
    assert tree.token.type == TokenType.CONCAT


def test_paper_example_2_char_range_and_quantifier() -> None:
    assert expand_char_class("[a-c]") == ["a", "b", "c"]
    tokens, concat_str = preprocess_regex("[a-b]{2,3}")
    assert concat_str == "[a-b]{2,3}"
    post_tokens, postfix_str = infix_to_postfix(tokens)
    assert postfix_str == "[a-b]{2,3}"
    tree = build_expression_tree(post_tokens)
    assert tree.token.type == TokenType.QUANTIFIER
    assert tree.token.min_rep == 2
    assert tree.token.max_rep == 3
    assert tree.left is not None and tree.left.token.type == TokenType.CHAR_RANGE


def test_paper_example_3_preprocessing_and_postfix() -> None:
    tokens, concat_str = preprocess_regex("(aa*+bb*)*")
    assert concat_str == "(a.a*+b.b*)*"
    post_tokens, postfix_str = infix_to_postfix(tokens)
    assert postfix_str == "aa*.bb*.+*"
    tree = build_expression_tree(post_tokens)
    assert tree.token.type == TokenType.STAR
