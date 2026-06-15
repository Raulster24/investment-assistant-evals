"""Render eval_results/results.json into a self-contained HTML report.

This is the shareable dashboard: it needs no server and no Phoenix, so the
results can be attached to a CI run or sent to a reviewer. Phoenix remains the
live, interactive dashboard for traces.

    python -m evals.report
"""
import html
import json
import pathlib

RESULTS = pathlib.Path("eval_results/results.json")
OUTPUT = pathlib.Path("eval_results/report.html")


def _bar(value: float, ok: bool) -> str:
    color = "#2e7d32" if ok else "#c62828"
    pct = int(round(value * 100))
    return (
        f'<div style="background:#eee;border-radius:4px;width:120px;height:14px;display:inline-block;vertical-align:middle">'
        f'<div style="background:{color};width:{pct}%;height:14px;border-radius:4px"></div></div> '
        f'<span style="font-variant-numeric:tabular-nums">{value:.2f}</span>'
    )


def render(payload: dict) -> str:
    s = payload["summary"]
    gate_ok = s["gate_passed"]
    gate_color = "#2e7d32" if gate_ok else "#c62828"
    rows = []
    for r in payload["results"]:
        metric_cells = "<br>".join(
            f'{html.escape(m["metric"])}: {_bar(m["score"], m["passed"])}' for m in r["metrics"]
        )
        reasons = "<br>".join(
            f'<em>{html.escape(m["metric"])}:</em> {html.escape(m["reason"])}' for m in r["metrics"] if m["reason"]
        )
        case_color = "#2e7d32" if r["passed"] else "#c62828"
        rows.append(
            f"""
    <tr>
      <td><strong>{html.escape(r['id'])}</strong><br><span style="color:#777">{html.escape(r['category'])}</span></td>
      <td>{html.escape(r['question'])}<details><summary style="cursor:pointer;color:#1565c0">answer &amp; reasoning</summary>
          <div style="margin-top:6px"><strong>Answer:</strong> {html.escape(r['answer'])}</div>
          <div style="margin-top:6px;color:#555">{reasons}</div></details></td>
      <td>{metric_cells}</td>
      <td style="color:{case_color};font-weight:600">{'PASS' if r['passed'] else 'FAIL'}</td>
    </tr>"""
        )

    metric_summary = "".join(
        f'<li><strong>{html.escape(k)}</strong>: avg {v["avg_score"]:.2f}, {v["passed"]}/{v["count"]} passed</li>'
        for k, v in s["by_metric"].items()
    )
    category_summary = "".join(
        f'<li><strong>{html.escape(k)}</strong>: {v["passed"]}/{v["total"]} cases passed</li>'
        for k, v in s["by_category"].items()
    )

    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Investment assistant eval report</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif; margin: 32px; color: #1a1a1a; }}
  h1 {{ margin-bottom: 4px; }}
  .gate {{ display:inline-block; padding:6px 14px; border-radius:6px; color:#fff; font-weight:700; background:{gate_color}; }}
  table {{ border-collapse: collapse; width: 100%; margin-top: 18px; }}
  th, td {{ text-align: left; padding: 10px; border-bottom: 1px solid #eee; vertical-align: top; }}
  th {{ background: #fafafa; }}
  .cards {{ display:flex; gap:24px; margin-top:16px; flex-wrap:wrap; }}
  .card {{ background:#fafafa; border:1px solid #eee; border-radius:8px; padding:14px 18px; }}
  ul {{ margin: 6px 0; padding-left: 18px; }}
</style></head>
<body>
  <h1>Investment assistant eval report</h1>
  <p>System under test: an investment Q&amp;A assistant (Claude + retrieval). Judge: an independent model.
     Cases passed: <strong>{s['passed']}/{s['total']}</strong> (pass rate {s['pass_rate']:.0%}).
     &nbsp; Gate (&ge; {s['gate_threshold']:.0%}): <span class="gate">{'PASSED' if gate_ok else 'FAILED'}</span></p>
  <div class="cards">
    <div class="card"><strong>By metric</strong><ul>{metric_summary}</ul></div>
    <div class="card"><strong>By category</strong><ul>{category_summary}</ul></div>
  </div>
  <table>
    <thead><tr><th>Case</th><th>Question</th><th>Metrics</th><th>Result</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
</body></html>"""


def main() -> None:
    if not RESULTS.exists():
        raise SystemExit("No results found. Run: python -m evals.run_evals")
    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    OUTPUT.write_text(render(payload), encoding="utf-8")
    print(f"Report written to {OUTPUT}")


if __name__ == "__main__":
    main()
