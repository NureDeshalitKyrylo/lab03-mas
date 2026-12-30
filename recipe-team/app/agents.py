"""LLM agents with distinct responsibilities and typed outputs."""

from google.adk.agents import Agent
from google.adk.models.base_llm import BaseLlm

from .schemas import DietReview, MethodReview, RecipeDraft

LANGUAGE = "Write all user-facing text in Ukrainian."


def build_agents(model: BaseLlm | str) -> dict[str, Agent]:
    """Build the recipe author and two independent expert reviewers."""
    author = Agent(
        name="recipe_author",
        model=model,
        description="Creates a detailed recipe from a structured request.",
        instruction=f"""
You are a recipe author. Create exactly one practical recipe using the
ingredients, serving count, allowed cooking methods, and restrictions in
{{request}}. Use the user's ingredients and do not introduce restricted foods.
Use only allowed_methods. Give 3-12 ordered, detailed steps. Apply feedback
from reviewers on revisions: {{feedback?}}
If an amount is missing, make a conservative assumption and list it.
{LANGUAGE}
""",
        output_schema=RecipeDraft,
        output_key="recipe_draft",
    )
    dietary = Agent(
        name="dietary_reviewer",
        model=model,
        description="Checks the recipe against the stated dietary restrictions.",
        instruction=f"""
You are a dietary-constraint reviewer. Compare {{recipe_draft}} with
{{request}}. Check every stated restriction, including ingredients and
cross-contact caveats when relevant. Do not rewrite the recipe. Set passed
false if any restriction is contradicted or cannot be verified from the draft.
Return at most 8 concise issues and list all checked restrictions.
{LANGUAGE}
""",
        output_schema=DietReview,
        output_key="diet_review",
    )
    method = Agent(
        name="method_reviewer",
        model=model,
        description="Checks cooking method compliance and step order.",
        instruction=f"""
You are a cooking-method reviewer. Compare {{recipe_draft}} with {{request}}.
Check that every cooking method is allowed and that the steps use no
prohibited equipment or method. Check that steps are ordered and actionable.
Do not rewrite the recipe. Set passed false when a method conflicts with the
request or instructions are too vague to follow. Return at most 8 issues.
{LANGUAGE}
""",
        output_schema=MethodReview,
        output_key="method_review",
    )
    return {"author": author, "dietary": dietary, "method": method}
