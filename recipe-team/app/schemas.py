"""Pydantic contracts exchanged by the recipe workflow agents."""

from typing import Literal

from pydantic import BaseModel, Field

CookingMethod = Literal["boiling", "simmering", "baking", "pan_cooking", "steaming"]


class Ingredient(BaseModel):
    """One ingredient with an amount and unit."""

    name: str = Field(min_length=1, description="Ingredient name")
    quantity: float = Field(gt=0, description="Positive amount")
    unit: str = Field(min_length=1, description="Unit, for example g or ml")


class RecipeRequest(BaseModel):
    """Structured user requirements for one recipe."""

    ingredients: list[Ingredient] = Field(min_length=1, max_length=20)
    servings: int = Field(ge=1, le=12)
    allowed_methods: list[CookingMethod] = Field(min_length=1)
    dietary_restrictions: list[str] = Field(default_factory=list, max_length=12)
    preferences: str = Field(default="", max_length=1000)


class RecipeDraft(BaseModel):
    """Recipe proposed by the author agent."""

    title: str = Field(min_length=1, max_length=120)
    servings: int = Field(ge=1, le=12)
    ingredients: list[Ingredient] = Field(min_length=1, max_length=20)
    cooking_methods: list[CookingMethod] = Field(min_length=1)
    steps: list[str] = Field(min_length=3, max_length=12)
    dietary_notes: list[str] = Field(default_factory=list, max_length=12)
    assumptions: list[str] = Field(default_factory=list, max_length=12)


class DietReview(BaseModel):
    """Review of the draft against the request's dietary restrictions."""

    passed: bool
    checked_restrictions: list[str] = Field(max_length=12)
    issues: list[str] = Field(max_length=8)


class MethodReview(BaseModel):
    """Review of cooking methods and step order."""

    passed: bool
    checked_methods: list[str] = Field(max_length=8)
    issues: list[str] = Field(max_length=8)
