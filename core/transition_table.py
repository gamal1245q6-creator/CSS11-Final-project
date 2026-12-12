"""Transition Table Generator for NFAs.

Formats the NFA transition function into a structured table with initial (>)
and accepting (*) state markers, input symbols, and λ transitions, with CSV export.
"""

from __future__ import annotations

import csv
import io

from core.nfa import EPSILON, NFA


def format_state_label(state: str, nfa: NFA) -> str:
    """Format a state name with '>' for initial and '*' for accepting states."""
    prefix = ""
    if state == nfa.start_state:
        prefix += ">"
    if state in nfa.accept_states:
        prefix += "*"
    return f"{prefix}{state}"


def generate_transition_table(nfa: NFA) -> tuple[list[str], list[dict[str, str]]]:
    """Generate transition table headers and rows for a normalized NFA.

    Returns:
        (columns, rows) where each row is a dict mapping column name to cell text.
    """
    columns = ["State", *nfa.alphabet, EPSILON]
    rows: list[dict[str, str]] = []

    for state in nfa.states:
        row: dict[str, str] = {"State": format_state_label(state, nfa)}
        sym_map = nfa.transitions.get(state, {})
        for sym in [*nfa.alphabet, EPSILON]:
            targets = sym_map.get(sym, [])
            row[sym] = ", ".join(targets) if targets else "-"
        rows.append(row)

    return columns, rows


def transition_table_to_csv(nfa: NFA) -> str:
    """Serialize the NFA transition table to a CSV string."""
    columns, rows = generate_transition_table(nfa)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()
