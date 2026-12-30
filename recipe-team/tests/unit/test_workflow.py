"""Workflow integration tests driven by ScriptedLlm; no network or API key."""

import asyncio

from app.agent import build_workflow
from app.baseline import build_solo_agent
from app.nodes import MAX_DRAFTS
from run_cli import run_once
from tests.fixtures import (
    AUTHOR,
    DIET_OK,
    DIET_REVIEWER,
    DRAFT,
    METHOD_OK,
    METHOD_REVIEWER,
    REQUEST,
)
from tests.scripted import ScriptedLlm


def run(script: dict[str, list[object]], request: str = REQUEST):
    model = ScriptedLlm(model="scripted", script=script)
    return asyncio.run(run_once(build_workflow(model), request)), model


def passing_script() -> dict[str, list[object]]:
    return {
        AUTHOR: [DRAFT],
        DIET_REVIEWER: [DIET_OK],
        METHOD_REVIEWER: [METHOD_OK],
    }


def test_happy_path_runs_author_and_both_reviewers():
    result, model = run(passing_script())
    assert result["state"]["stop_reason"] == "approved"
    assert "## Приготування" in result["state"]["report"]
    assert sorted(model.calls) == sorted([AUTHOR, DIET_REVIEWER, METHOD_REVIEWER])


def test_review_feedback_causes_one_bounded_revision():
    script = passing_script()
    script[AUTHOR] = [DRAFT, DRAFT]
    script[DIET_REVIEWER] = [
        {
            "passed": False,
            "checked_restrictions": ["веганський рецепт"],
            "issues": ["Уточніть склад бульйону."],
        },
        DIET_OK,
    ]
    script[METHOD_REVIEWER] = [METHOD_OK, METHOD_OK]
    result, model = run(script)
    assert result["state"]["stop_reason"] == "approved"
    assert model.calls.count(AUTHOR) == 2


def test_revision_cycle_stops_at_max_drafts():
    script = passing_script()
    script[DIET_REVIEWER] = [
        {
            "passed": False,
            "checked_restrictions": ["веганський рецепт"],
            "issues": ["Зауваження для повтору."],
        }
    ]
    script[METHOD_REVIEWER] = [METHOD_OK]
    result, model = run(script)
    assert result["state"]["stop_reason"] == "max_drafts"
    assert result["state"]["drafts"] == MAX_DRAFTS
    assert model.calls.count(AUTHOR) == MAX_DRAFTS


def test_invalid_draft_returns_to_author_before_reviewers():
    script = passing_script()
    invalid = {**DRAFT, "cooking_methods": ["baking"]}
    script[AUTHOR] = [invalid, DRAFT]
    script[DIET_REVIEWER] = [DIET_OK]
    script[METHOD_REVIEWER] = [METHOD_OK]
    result, model = run(script)
    assert result["state"]["stop_reason"] == "approved"
    assert model.calls[:2] == [AUTHOR, AUTHOR]


def test_invalid_request_is_rejected_without_model_calls():
    result, model = run({}, request="суп")
    assert model.calls == []
    assert any("Запит відхилено" in event["text"] for event in result["trace"])


def test_single_agent_baseline_returns_the_shared_output_contract():
    marker = "You are a recipe author and reviewer."
    response = {
        "recipe_draft": DRAFT,
        "diet_review": DIET_OK,
        "method_review": METHOD_OK,
        "assumptions": [],
    }
    model = ScriptedLlm(model="scripted", script={marker: [response]})
    result = asyncio.run(run_once(build_solo_agent(model), REQUEST))
    solo = result["state"]["solo_result"]
    assert solo["recipe_draft"]["title"] == DRAFT["title"]
    assert solo["diet_review"]["passed"] is True
