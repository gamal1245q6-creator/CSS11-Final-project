"""NFA Construction Engine.

Implements recursive NFA construction from an Expression Tree following the
automated framework methodology, with separate functions for every operator
and clean BFS state renumbering (Q0, Q1, ...).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from core.expression_tree import ExprNode
from core.preprocessing import TokenType, expand_char_class

EPSILON = "λ"


class StateIdGenerator:
    """Generates unique temporary state identifiers during NFA construction."""

    def __init__(self) -> None:
        self._counter = 0

    def next_state(self) -> str:
        state = f"S{self._counter}"
        self._counter += 1
        return state


@dataclass
class NFA:
    """Non-Deterministic Finite Automaton with epsilon (λ) transitions."""

    start_state: str
    accept_state: str
    transitions: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    states: list[str] = field(default_factory=list)
    accept_states: set[str] = field(default_factory=set)
    alphabet: list[str] = field(default_factory=list)

    def add_transition(self, src: str, symbol: str, dst: str) -> None:
        """Add a directed transition src --symbol--> dst."""
        if src not in self.transitions:
            self.transitions[src] = {}
        if symbol not in self.transitions[src]:
            self.transitions[src][symbol] = []
        if dst not in self.transitions[src][symbol]:
            self.transitions[src][symbol].append(dst)
        self.transitions.setdefault(dst, {})

    def merge_transitions_from(self, other: NFA) -> None:
        """Copy all transitions from another NFA fragment into this one."""
        for src, sym_map in other.transitions.items():
            self.transitions.setdefault(src, {})
            for sym, dsts in sym_map.items():
                for dst in dsts:
                    self.add_transition(src, sym, dst)

    def total_transitions(self) -> int:
        """Return the total number of directed transitions in the NFA."""
        return sum(
            len(dsts)
            for sym_map in self.transitions.values()
            for dsts in sym_map.values()
        )


def build_symbol_nfa(symbol: str, state_gen: StateIdGenerator) -> NFA:
    """Create a basic 2-state NFA for a single symbol (or λ)."""
    start = state_gen.next_state()
    accept = state_gen.next_state()
    nfa = NFA(start_state=start, accept_state=accept, accept_states={accept})
    nfa.add_transition(start, symbol, accept)
    return nfa


def concat_nfa(first: NFA, second: NFA) -> NFA:
    """Concatenate two NFAs by connecting first.accept to second.start via λ."""
    nfa = NFA(
        start_state=first.start_state,
        accept_state=second.accept_state,
        accept_states={second.accept_state},
    )
    nfa.merge_transitions_from(first)
    nfa.merge_transitions_from(second)
    nfa.add_transition(first.accept_state, EPSILON, second.start_state)
    return nfa


def union_nfa(first: NFA, second: NFA, state_gen: StateIdGenerator) -> NFA:
    """Construct the union (first + second) with new start and accept states."""
    new_start = state_gen.next_state()
    new_accept = state_gen.next_state()
    nfa = NFA(start_state=new_start, accept_state=new_accept, accept_states={new_accept})
    nfa.merge_transitions_from(first)
    nfa.merge_transitions_from(second)
    nfa.add_transition(new_start, EPSILON, first.start_state)
    nfa.add_transition(new_start, EPSILON, second.start_state)
    nfa.add_transition(first.accept_state, EPSILON, new_accept)
    nfa.add_transition(second.accept_state, EPSILON, new_accept)
    return nfa


def optional_nfa(sub: NFA, state_gen: StateIdGenerator) -> NFA:
    """Construct the optional NFA (sub?) allowing a direct λ skip path."""
    new_start = state_gen.next_state()
    new_accept = state_gen.next_state()
    nfa = NFA(start_state=new_start, accept_state=new_accept, accept_states={new_accept})
    nfa.merge_transitions_from(sub)
    nfa.add_transition(new_start, EPSILON, sub.start_state)
    nfa.add_transition(new_start, EPSILON, new_accept)
    nfa.add_transition(sub.accept_state, EPSILON, new_accept)
    return nfa


def kleene_star_nfa(sub: NFA, state_gen: StateIdGenerator) -> NFA:
    """Construct the Kleene star NFA (sub*) for zero or more repetitions."""
    new_start = state_gen.next_state()
    new_accept = state_gen.next_state()
    nfa = NFA(start_state=new_start, accept_state=new_accept, accept_states={new_accept})
    nfa.merge_transitions_from(sub)
    nfa.add_transition(new_start, EPSILON, sub.start_state)
    nfa.add_transition(new_start, EPSILON, new_accept)
    nfa.add_transition(sub.accept_state, EPSILON, sub.start_state)
    nfa.add_transition(sub.accept_state, EPSILON, new_accept)
    return nfa


def positive_closure_nfa(sub: NFA, state_gen: StateIdGenerator) -> NFA:
    """Construct the positive closure NFA (sub+) requiring at least one repetition."""
    new_start = state_gen.next_state()
    new_accept = state_gen.next_state()
    nfa = NFA(start_state=new_start, accept_state=new_accept, accept_states={new_accept})
    nfa.merge_transitions_from(sub)
    nfa.add_transition(new_start, EPSILON, sub.start_state)
    nfa.add_transition(sub.accept_state, EPSILON, sub.start_state)
    nfa.add_transition(sub.accept_state, EPSILON, new_accept)
    return nfa


def char_range_nfa(raw_class: str, state_gen: StateIdGenerator) -> NFA:
    """Expand an ASCII character class and construct its NFA using union."""
    chars = expand_char_class(raw_class)
    current = build_symbol_nfa(chars[0], state_gen)
    for ch in chars[1:]:
        nxt = build_symbol_nfa(ch, state_gen)
        current = union_nfa(current, nxt, state_gen)
    return current


def quantifier_nfa(
    child_node: ExprNode,
    min_rep: int,
    max_rep: int,
    state_gen: StateIdGenerator,
) -> NFA:
    """Construct an NFA for {min_rep, max_rep} using concatenation and optional."""
    fragments: list[NFA] = []

    for _ in range(min_rep):
        fragments.append(build_nfa_from_node(child_node, state_gen))

    for _ in range(max_rep - min_rep):
        sub = build_nfa_from_node(child_node, state_gen)
        fragments.append(optional_nfa(sub, state_gen))

    current = fragments[0]
    for frag in fragments[1:]:
        current = concat_nfa(current, frag)
    return current


def build_nfa_from_node(node: ExprNode, state_gen: StateIdGenerator) -> NFA:
    """Recursively construct an NFA fragment from an Expression Tree node."""
    tok = node.token

    if tok.type == TokenType.LITERAL:
        return build_symbol_nfa(tok.value, state_gen)

    if tok.type == TokenType.CHAR_RANGE:
        return char_range_nfa(tok.value, state_gen)

    if tok.type == TokenType.CONCAT:
        assert node.left is not None and node.right is not None
        left_nfa = build_nfa_from_node(node.left, state_gen)
        right_nfa = build_nfa_from_node(node.right, state_gen)
        return concat_nfa(left_nfa, right_nfa)

    if tok.type == TokenType.UNION:
        assert node.left is not None and node.right is not None
        left_nfa = build_nfa_from_node(node.left, state_gen)
        right_nfa = build_nfa_from_node(node.right, state_gen)
        return union_nfa(left_nfa, right_nfa, state_gen)

    if tok.type == TokenType.STAR:
        assert node.left is not None
        sub = build_nfa_from_node(node.left, state_gen)
        return kleene_star_nfa(sub, state_gen)

    if tok.type == TokenType.OPTIONAL:
        assert node.left is not None
        sub = build_nfa_from_node(node.left, state_gen)
        return optional_nfa(sub, state_gen)

    if tok.type == TokenType.PLUS:
        assert node.left is not None
        sub = build_nfa_from_node(node.left, state_gen)
        return positive_closure_nfa(sub, state_gen)

    if tok.type == TokenType.QUANTIFIER:
        assert node.left is not None
        assert tok.min_rep is not None and tok.max_rep is not None
        return quantifier_nfa(node.left, tok.min_rep, tok.max_rep, state_gen)

    raise ValueError(f"Unsupported expression tree node type: {tok.type}")


def _normalize_nfa(raw_nfa: NFA) -> NFA:
    """Renumber all reachable states in BFS order as Q0, Q1, ... and compute alphabet."""
    mapping: dict[str, str] = {}
    queue: deque[str] = deque([raw_nfa.start_state])
    mapping[raw_nfa.start_state] = "Q0"
    ordered_raw: list[str] = [raw_nfa.start_state]

    while queue:
        curr = queue.popleft()
        sym_map = raw_nfa.transitions.get(curr, {})
        # Deterministic ordering: non-epsilon symbols sorted, then epsilon
        symbols = sorted(s for s in sym_map if s != EPSILON)
        if EPSILON in sym_map:
            symbols.append(EPSILON)

        for sym in symbols:
            for dst in sym_map[sym]:
                if dst not in mapping:
                    mapping[dst] = f"Q{len(mapping)}"
                    ordered_raw.append(dst)
                    queue.append(dst)

    new_start = mapping[raw_nfa.start_state]
    new_accept = mapping[raw_nfa.accept_state]
    new_accepts = {mapping[s] for s in raw_nfa.accept_states if s in mapping}

    normalized = NFA(
        start_state=new_start,
        accept_state=new_accept,
        accept_states=new_accepts,
        states=[mapping[s] for s in ordered_raw],
    )

    alphabet_set: set[str] = set()
    for raw_src in ordered_raw:
        new_src = mapping[raw_src]
        normalized.transitions.setdefault(new_src, {})
        for sym, dsts in raw_nfa.transitions.get(raw_src, {}).items():
            if sym != EPSILON:
                alphabet_set.add(sym)
            for raw_dst in dsts:
                if raw_dst in mapping:
                    normalized.add_transition(new_src, sym, mapping[raw_dst])

    normalized.alphabet = sorted(alphabet_set)
    return normalized


def build_nfa(root: ExprNode) -> NFA:
    """Build a normalized NFA from an Expression Tree root."""
    state_gen = StateIdGenerator()
    raw_nfa = build_nfa_from_node(root, state_gen)
    return _normalize_nfa(raw_nfa)
