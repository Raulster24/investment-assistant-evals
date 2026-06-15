"""End-to-end eval runner.

For each golden case: ask the assistant (traced to Phoenix), grade the answer
with the category's DeepEval metrics (judged by an independent model), aggregate
pass/fail against thresholds, write a results artifact, and best-effort log the
scores back onto the Phoenix traces. Exit code reflects the gate, so CI can fail
the build when quality drops.

    python -m evals.run_evals [--limit N] [--no-phoenix] [--gate-threshold 0.85]
"""
import argparse
import json
import os
import pathlib
import sys
import time

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")

from deepeval.test_case import LLMTestCase  # noqa: E402

from assistant import InvestmentAssistant, setup_tracing  # noqa: E402
from assistant.config import config  # noqa: E402
from evals.metrics import metrics_for_category  # noqa: E402

DATASET = pathlib.Path(__file__).parent / "golden_dataset.json"
RESULTS_DIR = pathlib.Path("eval_results")


def grade_case(assistant: InvestmentAssistant, case: dict) -> dict:
    response = assistant.answer(case["question"])
    test_case = LLMTestCase(
        input=case["question"],
        actual_output=response.answer,
        expected_output=case["expected_answer"],
        retrieval_context=response.retrieval_context,
        context=response.retrieval_context,
    )

    metric_results = []
    for key, metric in metrics_for_category(case["category"], config.judge_model):
        metric.measure(test_case)
        metric_results.append(
            {
                "metric": key,
                "score": round(float(metric.score or 0.0), 3),
                "threshold": metric.threshold,
                "passed": bool(metric.is_successful()),
                "reason": (metric.reason or "").strip(),
            }
        )

    return {
        "id": case["id"],
        "category": case["category"],
        "question": case["question"],
        "answer": response.answer,
        "sources": response.sources,
        "span_id": response.span_id,
        "trace_id": response.trace_id,
        "metrics": metric_results,
        "passed": all(m["passed"] for m in metric_results),
    }


def summarize(results: list[dict], gate_threshold: float) -> dict:
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    by_category: dict[str, dict] = {}
    by_metric: dict[str, dict] = {}
    for r in results:
        cat = by_category.setdefault(r["category"], {"total": 0, "passed": 0})
        cat["total"] += 1
        cat["passed"] += int(r["passed"])
        for m in r["metrics"]:
            agg = by_metric.setdefault(m["metric"], {"count": 0, "score_sum": 0.0, "passed": 0})
            agg["count"] += 1
            agg["score_sum"] += m["score"]
            agg["passed"] += int(m["passed"])
    for agg in by_metric.values():
        agg["avg_score"] = round(agg["score_sum"] / agg["count"], 3) if agg["count"] else 0.0
        del agg["score_sum"]
    pass_rate = round(passed / total, 3) if total else 0.0
    return {
        "total": total,
        "passed": passed,
        "pass_rate": pass_rate,
        "gate_threshold": gate_threshold,
        "gate_passed": pass_rate >= gate_threshold,
        "by_category": by_category,
        "by_metric": by_metric,
    }


def log_to_phoenix(results: list[dict]) -> None:
    """Best-effort: attach metric scores to the Phoenix traces as span annotations."""
    rows = [r for r in results if r.get("span_id")]
    if not rows:
        return
    try:
        import pandas as pd
        from phoenix.client import Client

        client = Client()
        metric_names = {m["metric"] for r in rows for m in r["metrics"]}
        for name in metric_names:
            frames = []
            for r in rows:
                match = next((m for m in r["metrics"] if m["metric"] == name), None)
                if match:
                    frames.append(
                        {
                            "span_id": r["span_id"],
                            "score": match["score"],
                            "label": "pass" if match["passed"] else "fail",
                            "explanation": match["reason"],
                        }
                    )
            if frames:
                client.spans.log_span_annotations_dataframe(
                    dataframe=pd.DataFrame(frames),
                    annotation_name=name,
                    annotator_kind="LLM",
                )
        print("✓ Logged metric scores to Phoenix traces as annotations.")
    except Exception as exc:  # noqa: BLE001
        print(f"(Phoenix eval logging skipped: {exc})")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="grade only the first N cases")
    parser.add_argument("--no-phoenix", action="store_true", help="do not send traces to Phoenix")
    parser.add_argument("--gate-threshold", type=float, default=0.85, help="min case pass-rate for the gate")
    args = parser.parse_args()

    if not args.no_phoenix:
        try:
            setup_tracing()
        except Exception as exc:  # noqa: BLE001
            print(f"(Phoenix tracing unavailable, continuing without it: {exc})")

    assistant = InvestmentAssistant()
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    cases = data["cases"][: args.limit] if args.limit else data["cases"]

    print(f"Grading {len(cases)} cases | assistant={config.assistant_model} | judge={config.judge_model}\n")
    results = []
    for case in cases:
        result = grade_case(assistant, case)
        results.append(result)
        flag = "PASS" if result["passed"] else "FAIL"
        scores = " ".join(f"{m['metric']}={m['score']}" for m in result["metrics"])
        print(f"  [{flag}] {result['id']} ({result['category']}): {scores}")

    summary = summarize(results, args.gate_threshold)

    RESULTS_DIR.mkdir(exist_ok=True)
    payload = {"summary": summary, "results": results, "generated_at": int(time.time())}
    (RESULTS_DIR / "results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    if not args.no_phoenix:
        log_to_phoenix(results)

    print("\n=== Summary ===")
    print(f"Cases passed: {summary['passed']}/{summary['total']} (pass rate {summary['pass_rate']})")
    for metric, agg in summary["by_metric"].items():
        print(f"  {metric}: avg {agg['avg_score']} | {agg['passed']}/{agg['count']} passed")
    gate = "PASSED" if summary["gate_passed"] else "FAILED"
    print(f"\nGate (>= {args.gate_threshold}): {gate}")
    print(f"Results written to {RESULTS_DIR / 'results.json'}")
    return 0 if summary["gate_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
