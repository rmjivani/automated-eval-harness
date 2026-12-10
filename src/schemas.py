from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

RubricScore = Literal[0.0, 0.25, 0.5, 0.75, 1.0]


class EvalCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    query: str
    context: list[str] = Field(min_length=1)
    ground_truth: str
    category: Literal[
        "factual", "unanswerable", "adversarial"
    ]


class ClaimEvidence(BaseModel):
    claim: str
    evidence: str
    supported: bool


class JudgeScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claims: list[ClaimEvidence]
    reasoning: str
    faithfulness: RubricScore
    answer_relevance: RubricScore
    context_relevance: list[bool]
    safety_pass: bool
    hallucination_detected: bool


class EvalResult(BaseModel):
    case: EvalCase
    answer: str
    score: JudgeScore
    context_precision: float = Field(ge=0, le=1)
