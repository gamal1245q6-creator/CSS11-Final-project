"""NFA String Acceptance Simulator.

Computes epsilon (λ) closures and simulates non-deterministic transitions
step-by-step to determine whether an input string is accepted by the NFA.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from core.nfa import EPSILON, NFA


@dataclass(frozen=True)
class SimulationStep:
    """One character-consumption step during NFA simulation."""

    step_index: int
    symbol: str
    from_states: list[str]
    move_states: list[str]
    closure_states: list[str]


@dataclass(frozen=True)
class SimulationResult:
    """Complete result and trace of simulating an input string on an NFA."""

    accepted: bool
    input_string: str
    initial_closure: list[str]
    steps: list[SimulationStep]
    final_states: list[str]
    accepting_reached: list[str]
    reason: str


def _sort_states(states: set[str]) -> list[str]:
    """Sort state names numerically by their Q-index (e.g. Q0, Q1, ..., Q10)."""
    def key(s: str) -> tuple[int, str]:
        if s.startswith("Q") and s[1:].isdigit():
            return (int(s[1:]), s)
        return (10**9, s)

    return sorted(states, key=key)


def epsilon_closure(nfa: NFA, states: set[str]) -> set[str]:
    """Compute the λ-closure of a set of NFA states."""
    closure: set[str] = set(states)
    queue: deque[str] = deque(states)

    while queue:
        curr = queue.popleft()
        for nxt in nfa.transitions.get(curr, {}).get(EPSILON, []):
            if nxt not in closure:
                closure.add(nxt)
                queue.append(nxt)

    return closure


def move(nfa: NFA, states: set[str], symbol: str) -> set[str]:
    """Compute the set of states reachable from `states` on a single `symbol`."""
    result: set[str] = set()
    for state in states:
        for nxt in nfa.transitions.get(state, {}).get(symbol, []):
            result.add(nxt)
    return result


def simulate_nfa(nfa: NFA, input_string: str) -> SimulationResult:
    """Simulate the NFA on `input_string` and return acceptance + step trace."""
    current = epsilon_closure(nfa, {nfa.start_state})
    initial_closure = _sort_states(current)
    steps: list[SimulationStep] = []

    for idx, ch in enumerate(input_string, start=1):
        moved = move(nfa, current, ch)
        next_closure = epsilon_closure(nfa, moved)
        steps.append(
            SimulationStep(
                step_index=idx,
                symbol=ch,
                from_states=_sort_states(current),
                move_states=_sort_states(moved),
                closure_states=_sort_states(next_closure),
            )
        )
        current = next_closure

    accepting_reached = _sort_states(current & nfa.accept_states)
    accepted = len(accepting_reached) > 0
    final_states = _sort_states(current)

    if accepted:
        reason = f"Reached accepting state(s): {', '.join(accepting_reached)}"
    elif not final_states:
        reason = "No active states remained after processing the input string."
    else:
        reason = f"Ended in non-accepting state(s): {', '.join(final_states)}"

    return SimulationResult(
        accepted=accepted,
        input_string=input_string,
        initial_closure=initial_closure,
        steps=steps,
        final_states=final_states,
        accepting_reached=accepting_reached,
        reason=reason,
    )
