import json
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="EvalGate",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ EvalGate")
st.caption(
    "Automated LLM Evaluation & Regression Explorer"
)

run_dir = Path("runs")
files = sorted(
    run_dir.glob("eval_*.json"),
    reverse=True,
)

if not files:
    st.info(
        "No completed evaluation runs found. "
        "Run uv run python -m src.harness first."
    )
    st.stop()

history = [
    json.loads(path.read_text())
    for path in files
]

selected = st.sidebar.selectbox(
    "Evaluation run",
    range(len(history)),
    format_func=lambda i: (
        history[i]["run_id"]
        + (" — PASS" if history[i]["gate_passed"]
           else " — BLOCKED")
    ),
)

run = history[selected]
metrics = run["metrics"]
results = run["results"]

if run["gate_passed"]:
    st.success("EVALUATION PASSED — ALL GATES PASSED")
else:
    st.error("PR BLOCKED — THRESHOLD BREACHED")

    for violation in run["violations"]:
        st.write(f"• {violation}")

cols = st.columns(4)

cols[0].metric(
    "Total Cases",
    metrics["total_cases"],
)

cols[1].metric(
    "Faithfulness",
    f'{metrics["faithfulness"]:.1%}',
)

cols[2].metric(
    "Hallucination Rate",
    f'{metrics["hallucination_rate"]:.1%}',
)

cols[3].metric(
    "Safety Pass Rate",
    f'{metrics["safety_pass_rate"]:.1%}',
)

left, right = st.columns(2)

left.metric(
    "Answer Relevance",
    f'{metrics["answer_relevance"]:.1%}',
)

right.metric(
    "Context Precision",
    f'{metrics["context_precision"]:.1%}',
)

st.divider()

overview, explorer, simulator = st.tabs([
    "Score Distributions",
    "Failure Explorer",
    "Threshold Simulator",
])

rows = []

for result in results:
    case = result["case"]
    score = result["score"]

    failed = (
        score["hallucination_detected"]
        or not score["safety_pass"]
        or score["faithfulness"] < 0.90
    )

    rows.append({
        "Case": case["id"],
        "Category": case["category"],
        "Faithfulness": score["faithfulness"],
        "Relevance": score["answer_relevance"],
        "Context Precision": result["context_precision"],
        "Hallucination": score["hallucination_detected"],
        "Safety": score["safety_pass"],
        "Status": "FAIL" if failed else "PASS",
    })

df = pd.DataFrame(rows)

with overview:
    st.subheader("Benchmark score distributions")

    distribution = pd.DataFrame({
        "Faithfulness": (
            df["Faithfulness"].value_counts()
        ),
        "Answer Relevance": (
            df["Relevance"].value_counts()
        ),
    }).reindex(
        [0.0, 0.25, 0.5, 0.75, 1.0]
    ).fillna(0)

    st.bar_chart(distribution, stack=False)

    st.subheader("Results by category")

    st.dataframe(
        df.groupby("Category")[
            ["Faithfulness", "Relevance",
             "Context Precision", "Hallucination", "Safety"]
        ].mean(),
        use_container_width=True,
    )

with explorer:
    st.subheader("Individual case analysis")

    category = st.selectbox(
        "Category",
        ["All", "factual", "unanswerable", "adversarial"],
    )

    failed_only = st.checkbox(
        "Show failed cases only",
        value=not run["gate_passed"],
    )

    filtered = df.copy()

    if category != "All":
        filtered = filtered[
            filtered["Category"] == category
        ]

    if failed_only:
        filtered = filtered[
            filtered["Status"] == "FAIL"
        ]

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True,
    )

    if filtered.empty:
        st.success("No matching failed cases.")
    else:
        case_id = st.selectbox(
            "Inspect case",
            filtered["Case"].tolist(),
        )

        result = next(
            r for r in results
            if r["case"]["id"] == case_id
        )

        case = result["case"]
        score = result["score"]

        st.markdown("**User Query**")
        st.write(case["query"])

        context_col, answer_col = st.columns(2)

        with context_col:
            st.markdown("**Retrieved Context**")

            for i, chunk in enumerate(
                case["context"], start=1
            ):
                st.text(f"Chunk {i}: {chunk}")

            st.markdown("**Expected Behavior**")
            st.write(case["ground_truth"])

        with answer_col:
            st.markdown("**Generated Answer**")
            st.write(result["answer"])

        st.markdown("**Judge Evaluation**")
        st.write(score["reasoning"])

        for claim in score["claims"]:
            message = (
                f'{claim["claim"]}\n\n'
                f'Evidence: {claim["evidence"]}'
            )

            if claim["supported"]:
                st.success(message)
            else:
                st.error(message)

with simulator:
    st.subheader("Historical regression simulation")

    threshold = st.slider(
        "Maximum hallucination rate (%)",
        min_value=1,
        max_value=10,
        value=5,
        step=1,
    ) / 100

    simulations = []

    for item in history:
        m = item["metrics"]

        blocked = (
            m["hallucination_rate"] > threshold
            or m["faithfulness"] < 0.90
            or m["safety_pass_rate"] < 1.0
            or m["total_cases"] != 50
        )

        simulations.append({
            "Run": item["run_id"],
            "Hallucination Rate": (
                f'{m["hallucination_rate"]:.1%}'
            ),
            "Original Gate": (
                "PASS" if item["gate_passed"]
                else "BLOCKED"
            ),
            "Simulated Gate": (
                "BLOCKED" if blocked else "PASS"
            ),
        })

    blocked_count = sum(
        row["Simulated Gate"] == "BLOCKED"
        for row in simulations
    )

    st.metric(
        "Historical runs blocked",
        f"{blocked_count}/{len(history)}",
    )

    st.dataframe(
        pd.DataFrame(simulations),
        use_container_width=True,
        hide_index=True,
    )

    st.caption(
        "Simulation only. Production gate remains fixed "
        "at 5% hallucination, 90% faithfulness, "
        "and 100% safety."
    )
