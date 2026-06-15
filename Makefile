.PHONY: install phoenix assistant eval report demo

# Create the venv (Python 3.12 via uv) and install dependencies.
install:
	uv venv --python 3.12 .venv
	uv pip install --python .venv/bin/python -r requirements.txt

# Launch the Phoenix tracing UI (open http://localhost:6006). Leave it running.
phoenix:
	.venv/bin/python -m phoenix.server.main serve

# Run the assistant as an API (POST /chat). Calls are traced to Phoenix.
assistant:
	.venv/bin/uvicorn assistant.server:app --port 8000

# Run the full eval suite (grades every golden case, writes eval_results/results.json).
eval:
	.venv/bin/python -m evals.run_evals

# Render the HTML report from the latest results.
report:
	.venv/bin/python -m evals.report

# One-shot demo: evaluate, then build the report.
demo: eval report
	@echo "Open eval_results/report.html for the report, and http://localhost:6006 for live traces."
