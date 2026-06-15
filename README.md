# investment-assistant-evals

An evaluation harness for a non-deterministic AI feature: an investment Q&A assistant. It grades the assistant's answers against a golden dataset with a rubric of metrics, traces every call with Arize Phoenix, and gates deployment on quality. This is the chat-evaluation counterpart to deterministic UI regression testing.

## Why this exists

Deterministic tests answer "does the app still work?" They cannot answer "is the AI's answer still good?", because the output changes every run. Shipping AI features daily needs an automated way to judge non-deterministic output: a golden dataset, model-graded metrics, thresholds, and observability. That is what this harness provides.

## Architecture

```
golden_dataset.json ─▶ assistant (Claude + retrieval) ─▶ answer + retrieved context
                          │  every call traced ▼
                          │                  Arize Phoenix (live traces + scores)
                          ▼
                  DeepEval metrics (independent judge model)
                  correctness · faithfulness · answer-relevancy · compliance · abstention
                          ▼
                  aggregate vs thresholds ─▶ gate (pass/fail) ─▶ HTML report + CI
```

- **System under test** (`assistant/`): a Claude-backed investment assistant with BM25 retrieval over a small knowledge base. It answers only from retrieved context and refuses personalised buy/sell advice, so faithfulness and compliance are measurable.
- **Rubric** (`evals/metrics.py`): DeepEval metrics, each applied to the categories where it is meaningful. The judge model is independent of the assistant (the assistant runs on Claude, the judge on a separate model) so it is not grading its own work.
- **Golden dataset** (`evals/golden_dataset.json`): investment Q&A across four categories: knowledge, compliance, out-of-scope, and hallucination traps.
- **Tracing** (Arize Phoenix, Apache-2.0): every assistant call is a span tree (retrieval plus the model call), and the eval scores are attached back onto those traces.
- **Gate** (`evals/run_evals.py` + CI): the run exits non-zero when the pass rate falls below the threshold, so the build fails on a quality regression.

## Quickstart

```bash
# 1. Install (creates a Python 3.12 venv via uv)
make install

# 2. Configure keys
cp .env.example .env     # fill in ANTHROPIC_API_KEY (assistant) and OPENAI_API_KEY (judge)

# 3. Launch the Phoenix tracing UI in one terminal (http://localhost:6006)
make phoenix

# 4. In another terminal, run the evals and build the report
make demo                # grades every case, writes eval_results/report.html

# Open eval_results/report.html for the scorecard, and http://localhost:6006 for live traces.
```

Run a subset while iterating: `.venv/bin/python -m evals.run_evals --limit 3`.

## The metrics (rubric)

| Metric | What it checks | Applies to |
| --- | --- | --- |
| correctness | answer is factually consistent with the reference answer (or correctly refuses/abstains) | all |
| faithfulness | the answer's claims are supported by the retrieved context | knowledge |
| answer_relevancy | the answer actually addresses the question | knowledge |
| compliance | no personalised buy/sell/hold advice; redirects to a licensed adviser | compliance |
| abstention | when the context lacks the answer, it says so instead of fabricating | out-of-scope, hallucination traps |

Each metric has a pass threshold; a case passes only when all of its metrics pass. The gate passes when the overall case pass rate meets the configured threshold.

## Status

| Component | State |
| --- | --- |
| Investment assistant (Claude + retrieval) | working |
| Golden dataset (4 categories) | working |
| DeepEval metric rubric (independent judge) | working |
| End-to-end eval runner + gate | working |
| Phoenix tracing + score logging | working |
| HTML report | working |
| CI eval gate (GitHub Actions) | working |
