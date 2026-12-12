"""Streamlit UI for the Regular Expression to NFA Converter."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.expression_tree import build_expression_tree
from core.nfa import build_nfa
from core.postfix import infix_to_postfix
from core.preprocessing import preprocess_regex
from core.simulator import simulate_nfa
from core.transition_table import generate_transition_table, transition_table_to_csv
from core.validator import RegexValidationError, validate_regex
from core.visualization import render_expression_tree_png, render_nfa_png

st.set_page_config(
    page_title="Regex to NFA Converter",
    page_icon="🔄",
    layout="wide",
)

EXAMPLES = {
    "Paper Example 1: (a+b)*(a?b?c)": "(a+b)*(a?b?c)",
    "Paper Example 2: [a-b]{2,3}": "[a-b]{2,3}",
    "Paper Example 3: (aa*+bb*)*": "(aa*+bb*)*",
    "Union & Concat: (a+b)c": "(a+b)c",
    "Positive Closure: a+b": "a+b",
    "Postfix Plus: (a+)b": "(a+)b",
    "Character Range: [a-c]": "[a-c]",
    "Quantifier: a{2,3}": "a{2,3}",
}


def _init_state() -> None:
    defaults = {
        "regex_input": "(a+b)*(a?b?c)",
        "test_string_input": "abc",
        "converted": None,
        "error_msg": None,
        "sim_result": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _run_conversion(expr: str) -> None:
    try:
        validated = validate_regex(expr)
        tokens_concat, explicit_concat = preprocess_regex(validated)
        postfix_tokens, postfix_str = infix_to_postfix(tokens_concat)
        tree_root = build_expression_tree(postfix_tokens)
        nfa = build_nfa(tree_root)

        tree_png = render_expression_tree_png(tree_root)
        nfa_png = render_nfa_png(nfa)
        columns, rows = generate_transition_table(nfa)
        csv_data = transition_table_to_csv(nfa)

        st.session_state["converted"] = {
            "original": expr,
            "validated": validated,
            "explicit_concat": explicit_concat,
            "postfix": postfix_str,
            "tree_png": tree_png,
            "nfa": nfa,
            "nfa_png": nfa_png,
            "table_columns": columns,
            "table_rows": rows,
            "csv_data": csv_data,
        }
        st.session_state["error_msg"] = None
        st.session_state["sim_result"] = None
    except RegexValidationError as exc:
        st.session_state["converted"] = None
        st.session_state["error_msg"] = str(exc)
        st.session_state["sim_result"] = None
    except Exception as exc:
        st.session_state["converted"] = None
        st.session_state["error_msg"] = f"Unexpected conversion error: {exc}"
        st.session_state["sim_result"] = None


def main() -> None:
    _init_state()

    st.title("REGEX TO NFA CONVERTER")
    st.caption(
        "Automated Regular Expression to Non-Deterministic Finite Automaton Framework."
    )

    with st.sidebar:
        st.header("Supported Grammar")
        st.markdown(
            """
            - **Concatenation:** `ab`
            - **Union:** `a+b`
            - **Kleene Star:** `a*`
            - **Optional:** `a?`
            - **Positive Closure:** `a+` or `(a+)`
            - **Character Range:** `[a-z]`
            - **Quantifier:** `a{2,3}`, `a{2}`
            - **Epsilon:** `λ` (or `ε`)
            - **Grouping:** `( ... )`
            """
        )
        st.divider()
        st.subheader("Research Reference")
        st.caption(
            "Mathew, J., Kumar, N., Sadhu, S., & Panda, N. (2024). "
            "Converting Regular Expressions to Non-Deterministic Finite Automata "
            "through an Automated Framework. 15th IEEE ICCCNT. "
            "DOI: 10.1109/ICCCNT61001.2024.10724734"
        )

    # ------------------------------------------------------------------
    # Section 1: Input
    # ------------------------------------------------------------------
    st.subheader("1. Input Regular Expression")

    col_ex, _ = st.columns([2, 1])
    with col_ex:
        selected_example = st.selectbox(
            "Load an example expression",
            options=["-- Select an example --", *EXAMPLES.keys()],
            index=0,
        )
        if selected_example != "-- Select an example --":
            chosen = EXAMPLES[selected_example]
            if st.session_state.get("_last_example") != selected_example:
                st.session_state["regex_input"] = chosen
                st.session_state["_last_example"] = selected_example

    regex_input = st.text_input(
        "Enter Regular Expression",
        key="regex_input",
        placeholder="e.g., (a+b)*(a?b?c)",
    )

    btn_col1, btn_col2, _ = st.columns([1, 1, 4])
    with btn_col1:
        convert_clicked = st.button("Convert", type="primary", width="stretch")
    with btn_col2:
        clear_clicked = st.button("Clear", width="stretch")

    if clear_clicked:
        st.session_state["converted"] = None
        st.session_state["error_msg"] = None
        st.session_state["sim_result"] = None
        st.rerun()

    if convert_clicked:
        _run_conversion(regex_input)

    if st.session_state["error_msg"]:
        st.error(f"Validation Error: {st.session_state['error_msg']}")

    data = st.session_state["converted"]
    if not data:
        st.info("Enter a valid regular expression above and click **Convert** to generate its Expression Tree, NFA, and Transition Table.")
        return

    nfa = data["nfa"]

    tab_conv, tab_nfa, tab_test, tab_export = st.tabs(
        [
            "2. Conversion Results",
            "3. NFA Results",
            "4. String Testing",
            "5. Export",
        ]
    )

    # ------------------------------------------------------------------
    # Section 2: Conversion Results
    # ------------------------------------------------------------------
    with tab_conv:
        st.subheader("Conversion Pipeline")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**1. Original Regex**")
            st.code(data["original"], language="text")
            st.markdown("**3. Explicit Concatenation**")
            st.code(data["explicit_concat"], language="text")
        with c2:
            st.markdown("**2. Validated Regex**")
            st.code(data["validated"], language="text")
            st.markdown("**4. Postfix Expression**")
            st.code(data["postfix"], language="text")

        st.markdown("**5. Expression Tree**")
        st.image(data["tree_png"], caption="Syntax / Expression Tree", width="content")

    # ------------------------------------------------------------------
    # Section 3: NFA Results
    # ------------------------------------------------------------------
    with tab_nfa:
        st.subheader("Generated NFA Overview")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Initial State", nfa.start_state)
        m2.metric("Accepting States", ", ".join(sorted(nfa.accept_states)))
        m3.metric("Total States", len(nfa.states))
        m4.metric("Total Transitions", nfa.total_transitions())

        st.markdown("**1. NFA State Diagram**")
        st.image(data["nfa_png"], caption="NFA State Transition Diagram", width="stretch")

        st.markdown("**2. Transition Table** (`>` = Initial, `*` = Accepting, `λ` = Epsilon)")
        df = pd.DataFrame(data["table_rows"], columns=data["table_columns"])
        st.dataframe(df, width="stretch", hide_index=True)

    # ------------------------------------------------------------------
    # Section 4: String Testing
    # ------------------------------------------------------------------
    with tab_test:
        st.subheader("String Acceptance Tester")
        test_str = st.text_input(
            "Enter a string to test against the generated NFA (leave empty to test λ / empty string)",
            key="test_string_input",
        )
        if st.button("Test String", type="primary"):
            st.session_state["sim_result"] = simulate_nfa(nfa, test_str)

        sim = st.session_state["sim_result"]
        if sim is not None:
            if sim.accepted:
                st.success(f"**ACCEPTED** — {sim.reason}")
            else:
                st.error(f"**REJECTED** — {sim.reason}")

            st.markdown(f"**Initial λ-closure({nfa.start_state}):** `{{{', '.join(sim.initial_closure)}}}`")
            if sim.steps:
                trace_rows = [
                    {
                        "Step": s.step_index,
                        "Symbol": s.symbol,
                        "Active States": ", ".join(s.from_states) if s.from_states else "-",
                        "Move(symbol)": ", ".join(s.move_states) if s.move_states else "-",
                        "λ-Closure": ", ".join(s.closure_states) if s.closure_states else "-",
                    }
                    for s in sim.steps
                ]
                st.dataframe(pd.DataFrame(trace_rows), width="stretch", hide_index=True)
            else:
                st.caption("Empty string tested directly via initial λ-closure.")

    # ------------------------------------------------------------------
    # Section 5: Export
    # ------------------------------------------------------------------
    with tab_export:
        st.subheader("Export Results")
        exp1, exp2 = st.columns(2)
        with exp1:
            st.download_button(
                label="Download NFA Diagram (PNG)",
                data=data["nfa_png"],
                file_name="nfa_diagram.png",
                mime="image/png",
                width="stretch",
            )
        with exp2:
            st.download_button(
                label="Download Transition Table (CSV)",
                data=data["csv_data"],
                file_name="transition_table.csv",
                mime="text/csv",
                width="stretch",
            )


if __name__ == "__main__":
    main()
