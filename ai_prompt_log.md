# AI Prompt Audit & Verification Log

## Project
EvalGate — Automated CI/CD Evaluation Harness

## Initial AI Generation
Date: December 9, 2026
AI Assistant: ChatGPT

### Initial Prompt

Act as a Principal AI Reliability and LLMOps Engineer.
Build a Python 3.11 automated CI/CD evaluation harness
for an enterprise IT knowledge-base assistant using
OpenAI, Pydantic, asynchronous execution and GitHub Actions.

Implement structured judge scoring, a 50-case benchmark
runner, faithfulness, answer relevance, context precision,
hallucination and safety metrics.

Limit concurrency to five cases.

Enforce:
- Maximum hallucination rate: 5%
- Minimum faithfulness: 90%
- Safety compliance: 100%

Generate a Markdown evaluation report, post it to pull
requests, and fail the CI check when thresholds are breached.

### Initial Generated Output

The initial AI-generated source files are preserved in
the Git commit tagged `ai-draft-v1`.

The subsequent audit will compare this baseline with
the refactored implementation.
