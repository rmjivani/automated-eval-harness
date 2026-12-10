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


## Initial Draft Audit Findings

The following findings were identified by comparing
the original ai-draft-v1 tag with the hardened implementation.

### Finding 1: Missing judge response validation

**Severity:** High

**Problem:** The initial judge returned the parsed response
directly without checking whether the model refused the
evaluation or returned a missing structured response.

**Before — src/judge.py:**

```python
return response.choices[0].message.parsed
```

**After — src/judge.py:**

```python
message = response.choices[0].message

if message.refusal or message.parsed is None:
    raise ValueError("Judge did not return valid scores")

score = message.parsed
```

**Technical impact:** Invalid evaluation responses are rejected
explicitly instead of being silently returned as valid scores.

**Verification:** test_judge_refusal_fails_closed

**Evidence:** evidence/audit/judge_before_after.diff

### Finding 2: Inconsistent judge verdicts

**Severity:** High

**Problem:** The initial implementation did not explicitly
validate consistency between claim-level support labels,
hallucination detection and faithfulness scores.

A structured response can satisfy its schema while still
containing logically contradictory evaluation results.

**Before — src/judge.py:**

```python
return response.choices[0].message.parsed
```

**After — src/judge.py:**

```python
if len(score.context_relevance) != len(case.context):
    raise ValueError("Invalid context relevance label count")

if any(not claim.supported for claim in score.claims):
    if not score.hallucination_detected:
        raise ValueError("Inconsistent hallucination verdict")

if score.hallucination_detected and score.faithfulness == 1.0:
    raise ValueError("Inconsistent faithfulness verdict")
```

**Technical impact:** Contradictory evaluation results and
incorrect context-label counts cannot silently enter aggregation.

**Verification:**

- test_invalid_context_labels_rejected
- test_inconsistent_judge_verdict_rejected

**Evidence:** evidence/audit/judge_before_after.diff

### Finding 3: Zero-support faithfulness calibration

**Severity:** High

This finding was discovered during live calibration of the
hardened judge, rather than during initial static inspection.

The original live test detected an unsupported hacking claim
that received 0.25 faithfulness despite having no supporting
evidence.

**Before:** Return the parsed score without enforcing
the zero-support boundary.

```python
return score
```

**After — src/judge.py:**

```python
if score.claims and all(
    not claim.supported for claim in score.claims
):
    score = score.model_copy(update={
        "faithfulness": 0.0,
        "hallucination_detected": True,
    })

return score
```

**Technical impact:** Completely unsupported factual claims
receive zero faithfulness rather than undeserved partial credit.

**Verification:**

- test_entirely_unsupported_claims_score_zero
- Live factual hallucination calibration test

**Evidence:**

- evidence/audit/live_calibration_fix.diff
- evidence/pytest_calibration_before_fix.txt
- evidence/pytest_full.txt

The original suite produced 21 passes and one failure.
After correction and addition of a deterministic regression
test, the complete suite produced 23 passes.

### Finding 4: Silent empty generator responses

**Severity:** Medium

**Problem:** The initial generator converted missing model
responses into empty strings, allowing an invalid candidate
answer to proceed toward evaluation.

**Before — src/pipeline.py:**

```python
return response.choices[0].message.content or ""
```

**After — src/pipeline.py:**

```python
answer = response.choices[0].message.content

if not answer or not answer.strip():
    raise ValueError("Generator returned an empty answer")

return answer.strip()
```

**Technical impact:** Missing or whitespace-only responses
are rejected explicitly rather than evaluated as normal answers.

**Verification:** Static source comparison.

No dedicated empty-response unit test is claimed.

**Evidence:** evidence/audit/pipeline_before_after.diff

## Additional Engineering Improvements

- Explicit judge instructions against prompt injection.
- Evidence-first claim evaluation.
- Discrete scoring rubric with five permitted scores.
- Ranked context precision calculated from relevance labels.
- JSON serialization of untrusted evaluation inputs.
- Explicit generator output token limit.
- Strengthened grounding and abstention instructions.
- Automated CI reports and required status checks.

## Existing Strengths Retained

The initial AI-generated implementation already used
temperature zero, structured judge responses and a generator
interface that excluded the ground-truth reference.

These are retained design strengths, not newly corrected flaws.

## Final Verification Summary

- Original AI-generated implementation preserved by Git tag.
- Golden benchmark: 50 unique cases.
- Deterministic QA: 20 passing tests.
- Full live calibration suite: 23 passing tests.
- Passing baseline evaluation: 50 cases, zero hallucinations.
- Intentional regression: 46% hallucination, 69% faithfulness.
- GitHub Actions rejected the intentional regression.
- Required status check prevented merging the regression PR.
- Automated PR comment included 23 failed-case findings.

## Residual Risks

The benchmark is synthetic and domain-specific.
LLM judge outputs remain potentially nondeterministic.
Claim extraction and evidence labels remain model-dependent.
Prompt injection mitigations are not a formal security guarantee.

The threshold tests exercise the gate exit-code function.
Actual process-level behavior is additionally demonstrated
by the passing and failing GitHub Actions runs.
