"""Unit tests for NFA construction, transition table, simulation, and visualization."""

from core.expression_tree import build_expression_tree
from core.nfa import build_nfa
from core.postfix import infix_to_postfix
from core.preprocessing import preprocess_regex
from core.simulator import simulate_nfa
from core.transition_table import generate_transition_table, transition_table_to_csv
from core.visualization import render_expression_tree_png, render_nfa_png


def _compile(expr: str):
    tokens, _ = preprocess_regex(expr)
    post_tokens, _ = infix_to_postfix(tokens)
    tree = build_expression_tree(post_tokens)
    nfa = build_nfa(tree)
    return tree, nfa


def test_single_symbol() -> None:
    _, nfa = _compile("a")
    assert nfa.start_state == "Q0"
    assert len(nfa.accept_states) == 1
    assert simulate_nfa(nfa, "a").accepted is True
    assert simulate_nfa(nfa, "").accepted is False
    assert simulate_nfa(nfa, "aa").accepted is False
    assert simulate_nfa(nfa, "b").accepted is False


def test_concatenation() -> None:
    _, nfa = _compile("ab")
    assert simulate_nfa(nfa, "ab").accepted is True
    assert simulate_nfa(nfa, "a").accepted is False
    assert simulate_nfa(nfa, "b").accepted is False
    assert simulate_nfa(nfa, "ba").accepted is False


def test_union() -> None:
    _, nfa = _compile("a+b")
    assert simulate_nfa(nfa, "a").accepted is True
    assert simulate_nfa(nfa, "b").accepted is True
    assert simulate_nfa(nfa, "").accepted is False
    assert simulate_nfa(nfa, "ab").accepted is False


def test_kleene_star() -> None:
    _, nfa = _compile("a*")
    for s in ["", "a", "aa", "aaaaa"]:
        assert simulate_nfa(nfa, s).accepted is True
    for s in ["b", "ab", "ba"]:
        assert simulate_nfa(nfa, s).accepted is False


def test_optional() -> None:
    _, nfa = _compile("a?")
    assert simulate_nfa(nfa, "").accepted is True
    assert simulate_nfa(nfa, "a").accepted is True
    assert simulate_nfa(nfa, "aa").accepted is False


def test_positive_closure() -> None:
    _, nfa = _compile("a+")
    assert simulate_nfa(nfa, "").accepted is False
    for s in ["a", "aa", "aaaa"]:
        assert simulate_nfa(nfa, s).accepted is True
    assert simulate_nfa(nfa, "b").accepted is False


def test_union_concat_group() -> None:
    _, nfa = _compile("(a+b)c")
    assert simulate_nfa(nfa, "ac").accepted is True
    assert simulate_nfa(nfa, "bc").accepted is True
    assert simulate_nfa(nfa, "c").accepted is False
    assert simulate_nfa(nfa, "abc").accepted is False


def test_group_kleene_star() -> None:
    _, nfa = _compile("(a+b)*")
    for s in ["", "a", "b", "ab", "ba", "aabbba"]:
        assert simulate_nfa(nfa, s).accepted is True
    assert simulate_nfa(nfa, "abc").accepted is False


def test_quantifier() -> None:
    _, nfa = _compile("a{2,3}")
    assert simulate_nfa(nfa, "").accepted is False
    assert simulate_nfa(nfa, "a").accepted is False
    assert simulate_nfa(nfa, "aa").accepted is True
    assert simulate_nfa(nfa, "aaa").accepted is True
    assert simulate_nfa(nfa, "aaaa").accepted is False


def test_char_range() -> None:
    _, nfa = _compile("[a-c]")
    for s in ["a", "b", "c"]:
        assert simulate_nfa(nfa, s).accepted is True
    for s in ["", "d", "ab"]:
        assert simulate_nfa(nfa, s).accepted is False


def test_transition_table_and_exports() -> None:
    tree, nfa = _compile("(a+b)c")
    cols, rows = generate_transition_table(nfa)
    assert cols == ["State", "a", "b", "c", "λ"]
    assert len(rows) == len(nfa.states)
    assert rows[0]["State"].startswith(">")
    assert any("*" in r["State"] for r in rows)

    csv_text = transition_table_to_csv(nfa)
    assert "State,a,b,c,λ" in csv_text

    tree_png = render_expression_tree_png(tree)
    assert tree_png[:8] == b"\x89PNG\r\n\x1a\n"

    nfa_png = render_nfa_png(nfa)
    assert nfa_png[:8] == b"\x89PNG\r\n\x1a\n"
