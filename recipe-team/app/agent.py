"""ADK Workflow: author, parallel reviewers, bounded revision, report."""

import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk import Workflow
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import format_check, gate, intake, publish, reject

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def build_workflow(model: BaseLlm | str) -> Workflow:
    """Build the team graph with parallel reviewers and a bounded feedback loop."""
    agents = build_agents(model)
    reviews = JoinNode(name="review_join")
    return Workflow(
        name="recipe_team",
        max_concurrency=2,
        edges=[
            ("START", intake),
            (intake, {"ok": agents["author"], "reject": reject}),
            (agents["author"], format_check),
            (
                format_check,
                {
                    "ok": (agents["dietary"], agents["method"]),
                    "fix": agents["author"],
                },
            ),
            (agents["dietary"], reviews),
            (agents["method"], reviews),
            (reviews, gate),
            (gate, {"revise": agents["author"], "publish": publish}),
        ],
    )


root_agent = build_workflow(
    Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=2))
)
app = App(root_agent=root_agent, name="app")
