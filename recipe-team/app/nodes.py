"""Deterministic request, format, routing, and report nodes."""

from collections.abc import Mapping

from google.adk import Context, Event
from google.genai import types
from pydantic import BaseModel

from .schemas import RecipeDraft, RecipeRequest

MAX_DRAFTS = 3


def as_text(value: object) -> str:
    """Extract user text from an ADK Content object or string."""
    if isinstance(value, types.Content):
        return "".join(part.text or "" for part in value.parts or [])
    return value if isinstance(value, str) else ""


def intake(ctx: Context, node_input: object) -> Event:
    """Validate the structured request before any LLM agent is called."""
    text = as_text(node_input).strip()
    try:
        request = RecipeRequest.model_validate_json(text)
    except Exception as exc:
        return Event(
            route="reject",
            output=f"Очікується JSON запиту рецепта з коректними полями: {exc}",
        )
    ctx.state["request"] = request.model_dump(mode="json")
    ctx.state["drafts"] = 0
    ctx.state["feedback"] = ""
    ctx.state["format_issues"] = []
    ctx.state["stop_reason"] = ""
    return Event(route="ok", output=ctx.state["request"])


def _plain(value: object) -> dict:
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    return {}


def format_issues(draft_value: object, request_value: object) -> list[str]:
    """Check fields and method restrictions without an LLM call."""
    try:
        draft = RecipeDraft.model_validate(_plain(draft_value))
        request = RecipeRequest.model_validate(_plain(request_value))
    except Exception as exc:
        return [f"Некоректна структура рецепта: {exc}"]

    issues: list[str] = []
    if draft.servings != request.servings:
        issues.append("Кількість порцій не збігається із запитом.")
    forbidden = set(draft.cooking_methods) - set(request.allowed_methods)
    if forbidden:
        issues.append(f"Заборонені способи приготування: {sorted(forbidden)}.")
    requested_names = {item.name.casefold() for item in request.ingredients}
    output_names = {item.name.casefold() for item in draft.ingredients}
    if not requested_names.issubset(output_names):
        issues.append("У рецепті пропущено один або кілька заданих інгредієнтів.")
    if any(not step.strip() for step in draft.steps):
        issues.append("Кроки рецепта не можуть бути порожніми.")
    return issues


def format_check(ctx: Context, node_input: object) -> Event:
    """Return structurally invalid drafts to the author, bounded by MAX_DRAFTS."""
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    issues = format_issues(node_input, ctx.state.get("request", {}))
    if issues and ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправте формат та обмеження: " + " ".join(issues)
        return Event(route="fix", output=issues)
    ctx.state["format_issues"] = issues
    return Event(route="ok", output=node_input)


def gate(ctx: Context, node_input: object) -> Event:
    """Approve reviewed drafts or request one more bounded revision."""
    diet = _plain(ctx.state.get("diet_review", {}))
    method = _plain(ctx.state.get("method_review", {}))
    issues = list(diet.get("issues", [])) + list(method.get("issues", []))
    if ctx.state.get("format_issues"):
        issues.extend(ctx.state["format_issues"])
    passed = diet.get("passed") is True and method.get("passed") is True
    if passed and not issues:
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output="approved")
    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        ctx.state["final_issues"] = issues
        return Event(route="publish", output="max_drafts")
    ctx.state["feedback"] = (
        "; ".join(issues) or "Рецензенти не підтвердили відповідність."
    )
    return Event(route="revise", output=ctx.state["feedback"])


def render_report(state: Mapping) -> str:
    """Render the recipe and review outcome as Markdown."""
    draft = _plain(state.get("recipe_draft", {}))
    lines = [f"# {draft.get('title', 'Рецепт')}", ""]
    lines.append(f"**Порції:** {draft.get('servings', '?')}")
    lines += ["", "## Інгредієнти"]
    for item in draft.get("ingredients", []):
        lines.append(f"- {item.get('quantity')} {item.get('unit')} {item.get('name')}")
    lines += ["", "## Приготування"]
    for index, step in enumerate(draft.get("steps", []), 1):
        lines.append(f"{index}. {step}")
    lines += ["", f"**Перевірка:** {state.get('stop_reason', 'unknown')}."]
    if state.get("final_issues"):
        lines += ["", "## Невирішені зауваження"]
        lines.extend(f"- {issue}" for issue in state["final_issues"])
    return "\n".join(lines)


def publish(ctx: Context, node_input: object) -> Event:
    report = render_report(ctx.state.to_dict())
    ctx.state["report"] = report
    return Event(message=report, output=report)


def reject(ctx: Context, node_input: object) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)
