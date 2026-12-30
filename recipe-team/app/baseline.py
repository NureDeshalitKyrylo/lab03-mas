"""Single-agent baseline with the same result contract as the team."""

from google.adk.agents import Agent
from google.adk.models.base_llm import BaseLlm
from pydantic import BaseModel, Field

from .agents import LANGUAGE
from .schemas import DietReview, MethodReview, RecipeDraft


class RecipeTeamResult(BaseModel):
    """Unified output used by the solo baseline and team metrics."""

    recipe_draft: RecipeDraft
    diet_review: DietReview
    method_review: MethodReview
    assumptions: list[str] = Field(default_factory=list, max_length=12)


def build_solo_agent(model: BaseLlm | str) -> Agent:
    """Build one agent that drafts and checks a recipe in a single response."""
    return Agent(
        name="solo_recipe_agent",
        model=model,
        description="Creates and checks one recipe in a single turn.",
        instruction=f"""
You are a recipe author and reviewer. For the structured request, return one
RecipeDraft plus DietReview and MethodReview using the exact output schema.
Use every supplied ingredient, the requested serving count, and only allowed
cooking methods. Review every dietary restriction. Use 3-12 actionable steps.
If a restriction cannot be verified from the request, report that as an issue.
{LANGUAGE}
""",
        output_schema=RecipeTeamResult,
        output_key="solo_result",
    )
