"""Reusable requests and valid agent responses for workflow tests."""

import json

REQUEST = json.dumps(
    {
        "ingredients": [
            {"name": "картопля", "quantity": 200, "unit": "г"},
            {"name": "морква", "quantity": 80, "unit": "г"},
        ],
        "servings": 2,
        "allowed_methods": ["boiling"],
        "dietary_restrictions": ["веганський рецепт"],
        "preferences": "овочевий суп",
    },
    ensure_ascii=False,
)

DRAFT = {
    "title": "Простий овочевий суп",
    "servings": 2,
    "ingredients": [
        {"name": "картопля", "quantity": 200, "unit": "г"},
        {"name": "морква", "quantity": 80, "unit": "г"},
        {"name": "вода", "quantity": 700, "unit": "мл"},
    ],
    "cooking_methods": ["boiling"],
    "steps": [
        "Помийте та очистьте овочі.",
        "Наріжте картоплю й моркву однаковими невеликими шматочками.",
        "Доведіть воду до кипіння, додайте овочі та варіть до м’якості.",
    ],
    "dietary_notes": ["Рецепт не містить продуктів тваринного походження."],
    "assumptions": ["Кількість води можна змінити для бажаної густоти."],
}

DIET_OK = {
    "passed": True,
    "checked_restrictions": ["веганський рецепт"],
    "issues": [],
}
METHOD_OK = {"passed": True, "checked_methods": ["boiling"], "issues": []}

AUTHOR = "You are a recipe author."
DIET_REVIEWER = "You are a dietary-constraint reviewer."
METHOD_REVIEWER = "You are a cooking-method reviewer."
