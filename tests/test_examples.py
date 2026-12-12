"""Integration tests for the three research paper examples."""

from core.expression_tree import build_expression_tree
from core.nfa import build_nfa
from core.postfix import infix_to_postfix
from core.preprocessing import preprocess_regex
from core.simulator import simulate_nfa
from core.transition_table import generate_transition_table
from core.visualization import render_expression_tree_png, render_nfa_png


def _build_all(expr: str):
    tokens, concat_str = preprocess_regex(expr)
    post_tokens, post_str = infix_to_postfix(tokens)
    tree = build_expression_tree(post_tokens)
    nfa = build_nfa(tree)
    cols, rows = generate_transition_table(nfa)
    tree_png = render_expression_tree_png(tree)
    nfa_png = render_nfa_png(nfa)
    return concat_str, post_str, tree, nfa, cols, rows, tree_png, nfa_png


def test_paper_example_1() -> None:
    # (a+b)*(a?b?c)
    _, _, _, nfa, cols, rows, tree_png, nfa_png = _build_all("(a+b)*(a?b?c)")
    assert nfa.start_state == "Q0"
    assert len(nfa.accept_states) == 1
    assert len(rows) == len(nfa.states)
    assert cols == ["State", "a", "b", "c", "λ"]
    assert tree_png.startswith(b"\x89PNG")
    assert nfa_png.startswith(b"\x89PNG")

    accepted = ["c", "ac", "bc", "abc", "aaabc", "abababac", "bbbbbc"]
    rejected = ["", "a", "b", "ab", "ba", "ca", "cb", "abcc"]
    for s in accepted:
        assert simulate_nfa(nfa, s).accepted is True, f"Expected '{s}' to be accepted"
    for s in rejected:
        assert simulate_nfa(nfa, s).accepted is False, f"Expected '{s}' to be rejected"


def test_paper_example_2() -> None:
    # [a-b]{2,3}
    _, _, _, nfa, cols, rows, tree_png, nfa_png = _build_all("[a-b]{2,3}")
    assert nfa.start_state == "Q0"
    assert len(nfa.accept_states) == 1
    assert len(rows) == len(nfa.states)
    assert cols == ["State", "a", "b", "λ"]
    assert tree_png.startswith(b"\x89PNG")
    assert nfa_png.startswith(b"\x89PNG")

    accepted = ["aa", "ab", "ba", "bb", "aaa", "aab", "aba", "abb", "baa", "bab", "bba", "bbb"]
    rejected = ["", "a", "b", "aaaa", "abab", "c", "ac"]
    for s in accepted:
        assert simulate_nfa(nfa, s).accepted is True, f"Expected '{s}' to be accepted"
    for s in rejected:
        assert simulate_nfa(nfa, s).accepted is False, f"Expected '{s}' to be rejected"


def test_paper_example_3() -> None:
    # (aa*+bb*)*
    _, _, _, nfa, cols, rows, tree_png, nfa_png = _build_all("(aa*+bb*)*")
    assert nfa.start_state == "Q0"
    assert len(nfa.accept_states) == 1
    assert len(rows) == len(nfa.states)
    assert cols == ["State", "a", "b", "λ"]
    assert tree_png.startswith(b"\x89PNG")
    assert nfa_png.startswith(b"\x89PNG")

    accepted = ["", "a", "b", "aa", "bb", "ab", "ba", "aaabbb", "abbaaa"]
    rejected = ["c", "ac", "bc", "aba1"]
    for s in accepted:
        assert simulate_nfa(nfa, s).accepted is True, f"Expected '{s}' to be accepted"
    for s in rejected:
        assert simulate_nfa(nfa, s).accepted is False, f"Expected '{s}' to be rejected"
