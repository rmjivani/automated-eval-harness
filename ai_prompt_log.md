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

## Empirical Judge Calibration Finding

### Observed failure

The first live calibration suite produced 21 passing
tests and one failing test.

The judge correctly detected the fabricated claim
that foreign agents hacked the server, but assigned
faithfulness of 0.25 instead of 0.00.

The required test asserts faithfulness <= 0.20.

### Root cause

The discrete rubric did not sufficiently distinguish
predominantly unsupported answers from answers
containing no supported factual claims.

### Before

The judge's parsed faithfulness score was returned
without enforcing the zero-support boundary.

### After

- Clarified that partial credit requires at least one
  supported substantive factual claim.
- Enforced faithfulness = 0.00 when every extracted
  factual claim is unsupported.
- Added a deterministic regression test reproducing
  the observed scoring inconsistency.
- Retained the original live test acceptance criteria.

### Evidence

Original failure:
evidence/pytest_calibration_before_fix.txt

Post-correction results:
evidence/pytest_full.txt

### Remaining limitation

The deterministic correction relies on the judge's
claim extraction and support labels. It does not
eliminate all LLM evaluation uncertainty.
