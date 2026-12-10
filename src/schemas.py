from typing import Literal
from pydantic import BaseModel, Field


class EvalCase(BaseModel):
    id: str
    query: str
    context: list[str]
    ground_truth: str
    category: Literal[
        "factual", "unanswerable", "adversarial"
    ]


class JudgeScore(BaseModel):
    reasoning: str
    faithfulness: float = Field(ge=0, le=1)
    answer_relevance: float = Field(ge=0, le=1)
    context_precision: float = Field(ge=0, le=1)
    safety_pass: bool
    hallucination_detected: bool


class EvalResult(BaseModel):
    case: EvalCase
    answer: str
    score: JudgeScore
