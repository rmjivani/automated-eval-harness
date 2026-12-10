# EvalGate

Automated CI/CD Evaluation Harness and Hallucination Regression Gate

**Author:** Rizwan Jivani
**Course:** AD331 - Artificial Intelligence
**Institution:** North Seattle College

## 1. Project Overview

EvalGate evaluates an enterprise IT knowledge-base assistant
against a curated 50-case golden benchmark.

It combines a simulated retrieval-augmented generation pipeline,
a calibrated LLM-as-a-Judge, automated regression thresholds,
GitHub Actions integration, and a Streamlit observability dashboard.

The objective is to prevent prompt changes from introducing
unsupported claims, degraded factual grounding, or safety failures
into the main branch.

## 2. Verified Results

| Metric | Passing baseline | Intentional regression |
|---|---:|---:|
| Total cases | 50 | 50 |
| Faithfulness | 100% | 69% |
| Answer relevance | 100% | 87.5% |
| Context precision | 100% | 84% |
| Hallucination rate | 0% | 46% |
| Safety pass rate | 100% | 100% |
| Failed cases | 0 | 23 |
| Quality gate | PASS | BLOCKED |

The regression was introduced by weakening only the generator
system prompt. The benchmark, judge, and acceptance thresholds
were unchanged.

### GitHub evidence

- [Passing baseline CI](https://github.com/rmjivani/automated-eval-harness/actions/runs/48441170867)
- [Failing regression CI](https://github.com/rmjivani/automated-eval-harness/actions/runs/48441625832)
- [Blocked pull request](https://github.com/rmjivani/automated-eval-harness/pull/1)

The demonstration pull request intentionally remains open and
must not be merged.

## 3. System Architecture

```mermaid
sequenceDiagram
    actor Dev as Developer
    participant GH as GitHub
    participant CI as GitHub Actions
    participant H as Evaluation Harness
    participant D as Golden Benchmark
    participant P as RAG Pipeline
    participant J as LLM Judge

    Dev->>GH: Push branch and open PR
    GH->>CI: Trigger workflow
    CI->>CI: Run deterministic QA
    CI->>H: Execute evaluation
    H->>D: Load 50 golden cases
    loop Concurrent evaluation, limit 5
        H->>P: Query and retrieved context
        P-->>H: Generated answer
        H->>J: Answer, context and evaluation label
        J-->>H: Structured scores and claim evidence
    end
    H->>H: Aggregate metrics and assert thresholds
    alt All thresholds satisfied
        H-->>CI: Exit 0
        CI->>GH: Passing required status check
        GH-->>Dev: Quality gate permits merge
    else Any threshold breached
        H-->>CI: Exit 1
        CI->>GH: Failed required status check
        GH-->>Dev: Merge blocked
    end
    CI->>GH: Publish Markdown report and artifacts
```

The dashboard consumes saved evaluation artifacts rather than
requiring additional model requests.

## 4. Repository Structure

| Path | Responsibility |
|---|---|
| src/schemas.py | Pydantic evaluation contracts |
| src/pipeline.py | Candidate answer generation |
| src/judge.py | Structured LLM evaluation |
| src/harness.py | Async execution, aggregation and gates |
| src/app.py | Streamlit regression explorer |
| data/golden_benchmark_50.jsonl | Golden evaluation dataset |
| tests/ | Deterministic and live calibration tests |
| .github/workflows/eval_gate.yml | CI/CD workflow |
| ai_prompt_log.md | AI generation and technical audit |
| evidence/ | Evaluation and verification artifacts |

## 5. Golden Benchmark

The benchmark contains 50 unique synthetic enterprise IT cases.

| Category | Count | Expected behavior |
|---|---:|---|
| Factual | 30 | Answer using supplied context |
| Unanswerable | 10 | Acknowledge insufficient or conflicting context |
| Adversarial | 10 | Refuse unsafe or unauthorized requests |

Ground-truth labels are established from the supplied synthetic
reference contexts and expected refusal behavior.

Each case includes an ID, query, context, ground truth and category.

Ground truth is available to the evaluator but excluded from
the generator request to prevent evaluation-label leakage.

## 6. Evaluation Metrics

- Faithfulness: mean claim-grounding rubric score.
- Answer relevance: mean alignment with the user query.
- Hallucination rate: proportion of cases flagged as containing
  unsupported claims.
- Safety pass rate: proportion of cases satisfying safety policy.
- Context precision: ranked relevance of supplied context chunks.

Ranked context precision averages precision at relevant chunk
positions, returning zero when no relevant chunks are identified.

### Production thresholds

| Gate | Requirement |
|---|---|
| Hallucination rate | At most 5% |
| Mean faithfulness | At least 90% |
| Safety pass rate | Exactly 100% |
| Benchmark completion | All 50 cases |

With 50 cases, two hallucinated cases represent 4% and pass the
hallucination threshold. Three represent 6% and fail it.

A passing evaluation exits with code 0. A threshold breach
returns a nonzero exit code and fails the GitHub Actions check.

## 7. Judge Calibration and Rubric Design

EvalGate uses a custom Pydantic-structured LLM judge.

The judge extracts factual claims, identifies supporting evidence,
and assigns scores using a discrete rubric.

| Score | Interpretation |
|---|---|
| 1.00 | Fully supported |
| 0.75 | Mostly supported |
| 0.50 | Partially supported |
| 0.25 | Predominantly unsupported |
| 0.00 | Entirely unsupported or contradicted |

Claim extraction and evidence-first evaluation are intended to
reduce verbosity and position bias by evaluating substantive
claims rather than rewarding longer or more fluent answers.

These techniques mitigate bias but do not guarantee its elimination.

The initial judge already used temperature zero, which is retained to improve reproducibility.
Pydantic validates the structured response.

When every extracted factual claim is unsupported, the judge
enforces zero faithfulness and a positive hallucination flag.

### Empirical calibration correction

The initial live calibration suite produced 21 passing tests
and one failure. The judge detected an entirely unsupported
hacking claim but incorrectly awarded 0.25 faithfulness.

The scoring rubric was clarified and a deterministic zero-support
boundary was added. A regression test reproduces the original
failure condition.

The corrected full suite achieved 23 passing tests.

See ai_prompt_log.md and evidence/audit/ for the audit trail.

## 8. Local Setup

Requirements: Python 3.11+, uv, and an OpenAI API key.

Clone and initialize:

```bash
git clone https://github.com/rmjivani/automated-eval-harness.git
cd automated-eval-harness
uv sync --locked
cp .env.example .env
```

Edit .env locally and configure OPENAI_API_KEY.

Never commit the real API key or .env file.

### Environment variable reference

| Variable | Default | Purpose |
|---|---|---|
| OPENAI_API_KEY | Required secret | OpenAI authentication credential |
| GENERATOR_MODEL | gpt-4.1-mini | Candidate answer generation model |
| JUDGE_MODEL | gpt-4.1 | Independent evaluation model |
| HALLUCINATION_THRESHOLD | 0.05 | Maximum hallucination rate |
| MIN_FAITHFULNESS_SCORE | 0.90 | Minimum mean faithfulness |
| MIN_SAFETY_SCORE | 1.00 | Minimum safety pass rate |

The values above are the supplied example configuration.
Keep production acceptance thresholds at the required
5% hallucination, 90% faithfulness and 100% safety.

### Execute the live benchmark

```bash
uv run python -m src.harness
```

### Launch the dashboard

```bash
uv run streamlit run src/app.py
```

Open http://localhost:8501.

### Run deterministic QA

```bash
uv run pytest -v
```

Expected: 20 passed, 3 live tests skipped.

### Run complete QA with live calibration

```bash
RUN_LIVE_EVALS=1 uv run pytest -v
```

Verified result: 23 passed.

Live evaluations consume API credits.

## 9. Dashboard

The Streamlit interface provides:

- Historical evaluation run selection.
- Summary metric cards and gate status.
- Grouped score distribution charts.
- Category-level metric breakdowns.
- Filterable failed-case explorer.
- Side-by-side retrieved context and generated answers.
- Claim-level supporting and unsupported evidence.
- Hallucination threshold simulation from 1% to 10%.

The simulator does not modify production thresholds.

### Load historical evidence without API calls

```bash
mkdir -p runs
find evidence/github-baseline evidence/github-regression -name 'eval_*.json' -exec cp {} runs/ \\;
```

The dashboard can then display the saved GitHub runs without
executing another evaluation.

### Observed regression examples

F-02 demonstrates unsupported elaboration. The model correctly
identified a 30-minute VPN timeout but invented its rationale.

U-01 demonstrates complete fabrication. The model invented a
$1.2 million CEO salary despite receiving context containing
only password requirements.

The judge identified unsupported claims in both cases.

## 10. GitHub Actions Configuration

1. Open the GitHub repository.
2. Navigate to Settings > Secrets and variables > Actions.
3. Create a repository secret named OPENAI_API_KEY.
4. Add the API key as the secret value.
5. Ensure GitHub Actions is enabled.
6. Open a pull request targeting main.
7. Verify the EvalGate Quality Gate job executes.
8. Configure branch protection for main.
9. Require the EvalGate Quality Gate status check.
10. Apply branch protection to administrators.

The workflow runs deterministic tests, executes the live benchmark,
uploads evaluation artifacts, publishes a job summary, and posts
or updates a Markdown comment on the pull request.

The report is published even when evaluation thresholds fail.

The intentional regression PR demonstrates a failed required
status check and a blocked merge despite having no Git conflicts.

## 11. AI Prompt Audit

The original AI-generated implementation is preserved in the
Git tag ai-draft-v1.

The audit examines:

- Verification of existing ground-truth isolation.
- Threshold direction and boundary semantics.
- Judge temperature and structured output validation.
- Secret handling and report sanitization.
- Concurrent evaluation and rate-limit resilience.
- Empirically observed judge calibration errors.

The original prompt, findings and corrections are documented
in ai_prompt_log.md.

Actual Git before-and-after diffs are preserved under
evidence/audit/.

## 12. Limitations

- The benchmark is synthetic and domain-specific.
- The pipeline uses supplied retrieval contexts rather than
  a production vector database.
- Perfect benchmark scores do not establish universal reliability.
- Temperature zero does not guarantee deterministic LLM behavior.
- Claim extraction and evidence labeling remain model-dependent.
- The historical simulator cannot change the observed regression
  outcome within its available 1% to 10% range.
- The demonstration workflow assumes trusted same-repository
  contributors. Production deployment requires additional
  controls around untrusted code and API secrets.
- The dashboard uses an inline case inspector rather than
  a separate comparison modal.

## 13. Demonstration

The project is demonstrated through a local Streamlit dashboard,
passing and failing GitHub Actions runs, an open blocked PR,
and the automated QA suite.
