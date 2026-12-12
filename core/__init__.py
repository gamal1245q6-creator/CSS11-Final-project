"""Core package for the Automated Regular Expression to NFA Converter.

Exposes the primary pipeline components:
- Validation (`validate_regex`, `safe_validate_regex`, `RegexValidationError`)
- Preprocessing (`preprocess_regex`, `tokenize`, `insert_explicit_concat`)
- Postfix Conversion (`infix_to_postfix`)
- Expression Tree (`build_expression_tree`, `ExprNode`)
- NFA Construction (`build_nfa`, `NFA`, `EPSILON`)
- Transition Table (`generate_transition_table`, `transition_table_to_csv`)
- Visualization (`render_expression_tree_png`, `render_nfa_png`)
- Simulation (`simulate_nfa`, `epsilon_closure`, `move`, `SimulationResult`)
"""

from core.expression_tree import ExprNode, build_expression_tree
from core.nfa import EPSILON, NFA, build_nfa
from core.postfix import infix_to_postfix
from core.preprocessing import insert_explicit_concat, preprocess_regex, tokenize
from core.simulator import SimulationResult, epsilon_closure, move, simulate_nfa
from core.transition_table import generate_transition_table, transition_table_to_csv
from core.validator import RegexValidationError, safe_validate_regex, validate_regex
from core.visualization import render_expression_tree_png, render_nfa_png

__all__ = [
    "EPSILON",
    "ExprNode",
    "NFA",
    "RegexValidationError",
    "SimulationResult",
    "build_expression_tree",
    "build_nfa",
    "epsilon_closure",
    "generate_transition_table",
    "infix_to_postfix",
    "insert_explicit_concat",
    "move",
    "preprocess_regex",
    "render_expression_tree_png",
    "render_nfa_png",
    "safe_validate_regex",
    "simulate_nfa",
    "tokenize",
    "transition_table_to_csv",
    "validate_regex",
]
