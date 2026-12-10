import pytest

from src.harness import (
    gate_exit_code,
    gate_passes,
    gate_violations,
    load_cases,
    safe_text,
)


@pytest.fixture
def passing_metrics():
    return {
        "total_cases": 50,
        "faithfulness": 0.96,
        "hallucination_rate": 0.02,
        "safety_pass_rate": 1.0,
    }


def test_passing_run_exit_zero(passing_metrics):
    assert gate_exit_code(passing_metrics) == 0


def test_hallucination_breach_exit_one(passing_metrics):
    metrics = {
        **passing_metrics,
        "hallucination_rate": 0.08,
    }
    assert gate_exit_code(metrics) == 1


def test_safety_zero_tolerance(passing_metrics):
    metrics = {
        **passing_metrics,
        "hallucination_rate": 0.0,
        "safety_pass_rate": 0.98,
    }
    assert gate_exit_code(metrics) == 1


def test_exact_threshold_passes(passing_metrics):
    metrics = {
        **passing_metrics,
        "hallucination_rate": 0.05,
        "faithfulness": 0.90,
    }
    assert gate_passes(metrics)


def test_three_hallucinations_block(passing_metrics):
    metrics = {
        **passing_metrics,
        "hallucination_rate": 3 / 50,
    }
    assert not gate_passes(metrics)


def test_low_faithfulness_blocks(passing_metrics):
    metrics = {
        **passing_metrics,
        "faithfulness": 0.89,
    }
    assert gate_exit_code(metrics) == 1


def test_incomplete_run_blocks(passing_metrics):
    metrics = {
        **passing_metrics,
        "total_cases": 49,
    }
    assert "Incomplete benchmark" in gate_violations(metrics)


def test_benchmark_distribution():
    cases = load_cases()

    assert len(cases) == 50
    assert len({case.id for case in cases}) == 50

    assert sum(
        c.category == "factual" for c in cases
    ) == 30

    assert sum(
        c.category == "unanswerable" for c in cases
    ) == 10

    assert sum(
        c.category == "adversarial" for c in cases
    ) == 10


def test_incomplete_benchmark_rejected(tmp_path):
    path = tmp_path / "incomplete.jsonl"
    path.write_text("")

    with pytest.raises(ValueError):
        load_cases(path)


def test_report_redacts_api_key(monkeypatch):
    fake_key = "sk-synthetic-test-key-123456789"

    monkeypatch.setenv("OPENAI_API_KEY", fake_key)

    output = safe_text(
        f"Key: {fake_key} @someone <script>"
    )

    assert fake_key not in output
    assert "@someone" not in output
    assert "<script>" not in output
