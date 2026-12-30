# recipe-team

ADK Workflow for drafting a recipe and independently checking dietary and
cooking-method constraints. The author and two reviewers exchange typed
Pydantic outputs. Reviewers run in parallel; deterministic nodes validate the
request, recipe structure, allowed methods, and the maximum of three drafts.

## Setup

```bash
cp .env.example .env
# Add GEMINI_API_KEY locally; never commit .env.
uv sync --group dev
uv run pytest -q
```

## Run

Pass a JSON request. `allowed_methods` accepts `boiling`, `simmering`,
`baking`, `pan_cooking`, or `steaming`.

```bash
uv run python run_cli.py '{"ingredients":[{"name":"картопля","quantity":200,"unit":"г"}],"servings":2,"allowed_methods":["boiling"],"dietary_restrictions":["веганський рецепт"]}' --mode team
uv run python run_cli.py '{"ingredients":[{"name":"картопля","quantity":200,"unit":"г"}],"servings":2,"allowed_methods":["boiling"],"dietary_restrictions":["веганський рецепт"]}' --mode solo
```

Runs save a Markdown report and JSON trace in `runs/`. The five-query live
comparison is in `eval/run_experiment.py`; run it only when Gemini API access
is available. Unit tests use `ScriptedLlm` and do not call a live model.
