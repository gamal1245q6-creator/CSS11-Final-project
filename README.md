<div align="center">

# REGEX TO NFA CONVERTER

**Automated Regular Expression to Non-Deterministic Finite Automaton Framework**

*CS311: Introduction to Theoretical Computer Science — Individual Final Project (Phase 2)*

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Web%20App-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Tests](https://img.shields.io/badge/Pytest-72%20Passed-22C55E?logo=pytest&logoColor=white)](#testing)
[![IEEE ICCCNT 2024](https://img.shields.io/badge/Paper-IEEE%20ICCCNT%202024-00629B)](https://doi.org/10.1109/ICCCNT61001.2024.10724734)

</div>

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Research Paper Reference](#research-paper-reference)
3. [Conversion Pipeline & Architecture](#conversion-pipeline--architecture)
4. [Supported Operators & Precedence](#supported-operators--precedence)
5. [Project Structure & Module Guide](#project-structure--module-guide)
6. [Installation & Running the App](#installation--running-the-app)
7. [Sample Inputs & Generated Outputs](#sample-inputs--generated-outputs)
8. [Testing](#testing)
9. [Simplifications & Differences from the Paper](#simplifications--differences-from-the-paper)
10. [Acknowledgements](#acknowledgements)

---

## Project Overview

This application is a complete, interactive Python and Streamlit implementation of an automated **Regular Expression to Non-Deterministic Finite Automaton (NFA)** compiler. Users can enter **any valid regular expression** supported by the grammar and immediately inspect:

- **Input Validation & Preprocessing:** Syntax checking, binary union vs. positive closure disambiguation, and explicit concatenation insertion (`.`).
- **Postfix Conversion:** Stack-based Shunting-Yard conversion respecting operator precedence and parentheses.
- **Expression Tree:** Stack-constructed syntax tree rendered as a hierarchical diagram.
- **NFA Construction:** Modular recursive construction from the expression tree using `λ` (epsilon) transitions and BFS state numbering (`Q0, Q1, ...`).
- **Transition Table & Graph:** Interactive transition matrix (`>` initial, `*` accepting, `λ` epsilon) and layered NFA state diagram, exportable as **CSV** and **PNG**.
- **String Acceptance Tester:** Live `λ`-closure NFA simulator displaying `ACCEPTED` / `REJECTED` with a full step-by-step state trace.

---

## Research Paper Reference

- **Title:** *Converting Regular Expressions to Non-Deterministic Finite Automata through an Automated Framework*
- **Authors:** Joel Mathew, Nishit Kumar, Sreeharsha Sadhu, and Niharika Panda
- **Conference:** 15th International Conference on Computing Communication and Networking Technologies (IEEE ICCCNT), 2024
- **DOI:** [`10.1109/ICCCNT61001.2024.10724734`](https://doi.org/10.1109/ICCCNT61001.2024.10724734)

> **Academic Integrity Note:** This repository is an independent Phase 2 implementation inspired by the methodology described in the paper above. It does not claim to reproduce the original authors' source code.

---

## Conversion Pipeline & Architecture

```mermaid
flowchart LR
    A["User Input"] --> B["Validator<br/>(validator.py)"]
    B --> C["Preprocessing<br/>(preprocessing.py)"]
    C --> D["Postfix Stack<br/>(postfix.py)"]
    D --> E["Expression Tree<br/>(expression_tree.py)"]
    E --> F["NFA Engine<br/>(nfa.py)"]
    F --> G["Transition Table<br/>(transition_table.py)"]
    F --> H["NFA Diagram<br/>(visualization.py)"]
    F --> I["String Simulator<br/>(simulator.py)"]
```

### How Each Stage Works

1. **Validation (`validate_regex`):** Rejects empty input, whitespace, unbalanced parentheses, empty `()`, invalid character ranges (e.g. `[z-a]`, `[]`), invalid quantifier bounds (e.g. `{3,2}`, `{2,}`), and missing operands.
2. **Preprocessing (`preprocess_regex`):** Tokenizes the expression, resolves `+` into binary `UNION` (`+`) vs. postfix `PLUS` (`⁺`), and inserts explicit concatenation tokens (`.`).
3. **Postfix Conversion (`infix_to_postfix`):** Uses the Shunting-Yard algorithm to produce an unambiguous postfix token stream.
4. **Expression Tree (`build_expression_tree`):** Builds an `ExprNode` tree using a stack where leaves are symbols/character ranges and internal nodes are operators.
5. **NFA Construction (`build_nfa`):** Recursively evaluates the tree using dedicated functions (`concat_nfa`, `union_nfa`, `optional_nfa`, `kleene_star_nfa`, `positive_closure_nfa`, `char_range_nfa`, `quantifier_nfa`), then normalizes reachable states in BFS order (`Q0, Q1, ...`).
6. **Table, Visualization & Simulation:** Formats the transition matrix (`generate_transition_table`), renders PNG diagrams (`render_expression_tree_png`, `render_nfa_png`), and simulates strings via `λ`-closure (`simulate_nfa`).

---

## Supported Operators & Precedence

| Operator | Syntax | Description | Precedence | Associativity |
| :--- | :--- | :--- | :---: | :---: |
| Grouping | `( ... )` | Sub-expression grouping | Highest | — |
| Kleene Star | `a*` | Zero or more repetitions | 3 | Postfix |
| Optional | `a?` | Zero or one repetition | 3 | Postfix |
| Positive Closure | `a+`, `(a+)` | One or more repetitions | 3 | Postfix |
| Quantifier | `a{m,n}`, `a{m}` | Bounded repetitions (`m` to `n`) | 3 | Postfix |
| Character Range | `[a-z]` | Union of ASCII characters in range | Operand | — |
| Concatenation | `ab`, `a.b` | Sequential concatenation | 2 | Left |
| Union | `a+b` | Alternation between two expressions | 1 | Left |
| Epsilon | `λ`, `ε` | Empty string transition | Operand | — |

---

## Project Structure & Module Guide

```text
regex_to_nfa/
├── app.py                     # Streamlit interactive UI (5 sections + exports)
├── requirements.txt           # Python dependencies
├── README.md                  # Project documentation
├── .gitignore                 # Git ignore rules
├── core/
│   ├── __init__.py            # Public package exports
│   ├── validator.py           # Syntax & bounds validation
│   ├── preprocessing.py       # Tokenization & explicit concatenation (.)
│   ├── postfix.py             # Stack-based Shunting-Yard conversion
│   ├── expression_tree.py     # Stack-based Expression Tree builder
│   ├── nfa.py                 # Modular NFA construction + BFS normalization
│   ├── transition_table.py    # Transition table generator & CSV exporter
│   ├── visualization.py       # NetworkX + Matplotlib PNG diagram renderer
│   └── simulator.py           # λ-closure & step-by-step string simulator
├── tests/
│   ├── __init__.py            # Test suite overview
│   ├── test_validator.py      # Valid & invalid syntax test cases
│   ├── test_postfix.py        # Preprocessing, postfix & tree tests
│   ├── test_nfa.py            # Operator, table, export & simulator tests
│   └── test_examples.py       # End-to-end tests for all 3 paper examples
└── outputs/
    ├── .gitkeep               # Directory marker
    ├── example1_*.{png,csv}   # Generated outputs for (a+b)*(a?b?c)
    ├── example2_*.{png,csv}   # Generated outputs for [a-b]{2,3}
    └── example3_*.{png,csv}   # Generated outputs for (aa*+bb*)*
```

---

## Installation & Running the App

### 1. Prerequisites
- Python **3.11 or newer** (verified on Python 3.13.9)

### 2. Install Dependencies
```bash
cd regex_to_nfa
pip install -r requirements.txt
```

### 3. Launch the Streamlit Application
```bash
streamlit run app.py
```
Open the URL printed in the terminal (default: `http://localhost:8501`).

---

## Sample Inputs & Generated Outputs

All three benchmark expressions from **Section IV (Observation)** of the research paper are verified and stored in `outputs/`:

| # | Input Regex | Explicit Concatenation | Postfix Expression | States | Transitions | Accepted Samples | Rejected Samples |
| :-: | :--- | :--- | :--- | :-: | :-: | :--- | :--- |
| **1** | `(a+b)*(a?b?c)` | `(a+b)*.(a?.b?.c)` | `ab+*a?b?.c..` | 18 (`Q0`→`Q17`) | 22 | `c`, `ac`, `abc`, `aaabc` | `""`, `a`, `ab`, `abcc` |
| **2** | `[a-b]{2,3}` | `[a-b]{2,3}` | `[a-b]{2,3}` | 20 (`Q0`→`Q14`) | 23 | `aa`, `ab`, `bba`, `bbb` | `""`, `a`, `aaaa`, `c` |
| **3** | `(aa*+bb*)*` | `(a.a*+b.b*)*` | `aa*.bb*.+*` | 16 (`Q0`→`Q2`) | 22 | `""`, `a`, `b`, `aaabbb` | `c`, `ac`, `bc` |

### Visual Preview — Paper Example 1: `(a+b)*(a?b?c)`

<p align="center">
  <img src="outputs/example1_tree.png" alt="Expression Tree for Example 1" width="48%" />
  <img src="outputs/example1_nfa.png" alt="NFA State Diagram for Example 1" width="85%" />
</p>

> Full PNG diagrams and CSV transition tables for all three examples are available in [`outputs/`](outputs/).

---

## Testing

Run the full automated test suite (72 unit and integration tests) from inside `regex_to_nfa/`:

```bash
python -m pytest -v
```

Test coverage includes:
- **Syntax Validation:** Empty input, unbalanced parentheses, invalid character ranges, invalid quantifier bounds, unsupported operators.
- **Operator Semantics:** Single symbol, concatenation, union, Kleene star, optional, positive closure, character ranges, quantifiers, and mixed expressions.
- **Paper Benchmarks:** Language equivalence, transition tables, and PNG/CSV exports for all three paper examples.

---

## Simplifications & Differences from the Paper

1. **Visualization Engine:** Rather than requiring an external Graphviz `dot` binary installation, diagrams are rendered directly in Python using **NetworkX** (layered BFS layout with barycenter ordering) and **Matplotlib** (curved Bezier edges, double-circle accepting states, and color-coded nodes).
2. **Disambiguating `+` (Union vs. Positive Closure):** Because `+` serves as both binary union (`a+b`) and postfix positive closure (`a+`), `+` followed by an operand or `(`/`[` is parsed as binary union, whereas `+` at the end of an expression or before `)`, `*`, `?`, `{`, `+`, or `.` is parsed as postfix positive closure (`⁺`).
3. **State Numbering:** Each modular NFA fragment creates its own fresh start and accept states, and the final NFA is normalized in BFS order (`Q0, Q1, ...`) from the start state. Consequently, state counts/IDs may differ from the paper's figures while preserving **100% language equivalence**.

---

## Acknowledgements

- Original methodology: Mathew, J., Kumar, N., Sadhu, S., & Panda, N. (2024), *Converting Regular Expressions to Non-Deterministic Finite Automata through an Automated Framework*, 15th IEEE ICCCNT ([DOI: 10.1109/ICCCNT61001.2024.10724734](https://doi.org/10.1109/ICCCNT61001.2024.10724734)).
- Built with [Python](https://www.python.org/), [Streamlit](https://streamlit.io/), [NetworkX](https://networkx.org/), [Matplotlib](https://matplotlib.org/), [Pandas](https://pandas.pydata.org/), and [Pytest](https://pytest.org/).
