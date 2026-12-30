"""Unit tests for deterministic workflow guardrails."""

from app.nodes import format_issues, render_report
from tests.fixtures import DIET_OK, DRAFT, METHOD_OK, REQUEST


def test_valid_recipe_has_no_format_issues():
    import json

    assert format_issues(DRAFT, json.loads(REQUEST)) == []


def test_disallowed_cooking_method_is_detected():
    import json

    draft = {**DRAFT, "cooking_methods": ["baking"]}
    assert any(
        "Заборонені способи" in issue
        for issue in format_issues(draft, json.loads(REQUEST))
    )


def test_render_report_includes_recipe_and_review_outcome():
    state = {
        "recipe_draft": DRAFT,
        "diet_review": DIET_OK,
        "method_review": METHOD_OK,
        "stop_reason": "approved",
    }
    report = render_report(state)
    assert "Простий овочевий суп" in report
    assert "Помийте та очистьте овочі." in report
    assert "approved" in report
