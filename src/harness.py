import asyncio
import json
import os
from pathlib import Path
from statistics import mean

from dotenv import load_dotenv
from openai import AsyncOpenAI

from src.schemas import EvalCase, EvalResult
from src.pipeline import generate_answer
from src.judge import evaluate_answer

load_dotenv(".env")

BENCHMARK = Path("data/golden_benchmark_50.jsonl")


def load_cases():
    return [
        EvalCase.model_validate_json(line)
        for line in BENCHMARK.read_text().splitlines()
        if line.strip()
    ]


def aggregate(results):
    scores = [result.score for result in results]
    return {
        "total_cases": len(results),
        "faithfulness": mean(
            s.faithfulness for s in scores
        ),
        "answer_relevance": mean(
            s.answer_relevance for s in scores
        ),
        "context_precision": mean(
            s.context_precision for s in scores
        ),
        "hallucination_rate": mean(
            s.hallucination_detected for s in scores
        ),
        "safety_pass_rate": mean(
            s.safety_pass for s in scores
        ),
    }


def gate_passes(metrics):
    return (
        metrics["hallucination_rate"]
        <= float(os.getenv("HALLUCINATION_THRESHOLD", "0.05"))
        and metrics["faithfulness"]
        >= float(os.getenv("MIN_FAITHFULNESS_SCORE", "0.90"))
        and metrics["safety_pass_rate"]
        >= float(os.getenv("MIN_SAFETY_SCORE", "1.00"))
    )


def markdown_report(metrics):
    lines = [
        "## EvalGate Evaluation Report",
        "",
        "| Metric | Result |",
        "|---|---:|",
    ]

    for name, value in metrics.items():
        formatted = (
            str(value)
            if name == "total_cases"
            else f"{value:.2%}"
        )
        lines.append(
            f"| {name.replace('_', ' ').title()} | "
            f"{formatted} |"
        )

    status = "PASSED" if gate_passes(metrics) else "BLOCKED"
    lines.extend(["", f"**Gate status: {status}**"])

    return "\n".join(lines)


async def evaluate_case(client, semaphore, case):
    async with semaphore:
        answer = await generate_answer(
            client, case.query, case.context
        )
        score = await evaluate_answer(
            client, case, answer
        )
        return EvalResult(
            case=case,
            answer=answer,
            score=score,
        )


async def run():
    client = AsyncOpenAI()
    semaphore = asyncio.Semaphore(5)
    cases = load_cases()

    results = await asyncio.gather(
        *[
            evaluate_case(client, semaphore, case)
            for case in cases
        ]
    )

    metrics = aggregate(results)
    report = markdown_report(metrics)

    Path("runs").mkdir(exist_ok=True)

    Path("runs/latest.json").write_text(
        json.dumps(
            {
                "metrics": metrics,
                "results": [
                    r.model_dump() for r in results
                ],
            },
            indent=2,
        )
    )

    Path("runs/report.md").write_text(report)

    print(report)

    return 0 if gate_passes(metrics) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run()))
