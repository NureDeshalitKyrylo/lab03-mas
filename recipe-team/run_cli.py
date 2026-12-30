"""Run the recipe team or one-agent baseline and save a trace.

Usage: uv run python run_cli.py '<RecipeRequest JSON>' [--mode team|solo]
"""

import argparse
import asyncio
import json
import time
from collections import defaultdict
from pathlib import Path

from google.adk import Workflow
from google.adk.runners import InMemoryRunner
from google.genai import types

APP_NAME = "recipe_team"


async def run_once(agent, request: str) -> dict:
    """Run one system and collect state, events, model calls, tokens, and time."""
    runner = InMemoryRunner(agent=agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(
        app_name=APP_NAME, user_id="student"
    )
    trace: list[dict] = []
    calls: dict[str, int] = defaultdict(int)
    tokens: dict[str, int] = defaultdict(int)
    started = time.perf_counter()
    message = types.Content(role="user", parts=[types.Part(text=request)])
    async for event in runner.run_async(
        user_id="student", session_id=session.id, new_message=message
    ):
        text = ""
        if event.content and event.content.parts:
            text = "".join(part.text or "" for part in event.content.parts)
        if event.usage_metadata:
            calls[event.author] += 1
            tokens[event.author] += event.usage_metadata.total_token_count or 0
        elif (
            text
            and event.author != "user"
            and not (isinstance(agent, Workflow) and event.author == agent.name)
        ):
            calls[event.author] += 1
        route = event.actions.route if event.actions else None
        node = event.node_info.path if event.node_info else ""
        trace.append(
            {
                "author": event.author,
                "node": (node or "").split("/")[-1],
                "route": route,
                "text": text[:400],
            }
        )
    session = await runner.session_service.get_session(
        app_name=APP_NAME, user_id="student", session_id=session.id
    )
    if session is None:
        raise RuntimeError("ADK session was not available after the workflow run.")
    return {
        "state": dict(session.state),
        "trace": trace,
        "llm_calls": dict(calls),
        "tokens": dict(tokens),
        "seconds": round(time.perf_counter() - started, 3),
    }


def main() -> None:
    from dotenv import load_dotenv
    from google.adk.models import Gemini
    from google.genai import types as genai_types

    from app.agent import MODEL, build_workflow
    from app.baseline import build_solo_agent
    from app.nodes import render_report

    load_dotenv(Path(__file__).resolve().parent / ".env")
    parser = argparse.ArgumentParser()
    parser.add_argument("request", help="JSON matching RecipeRequest")
    parser.add_argument("--mode", choices=("team", "solo"), default="team")
    args = parser.parse_args()
    model = Gemini(
        model=MODEL,
        retry_options=genai_types.HttpRetryOptions(attempts=1),
    )
    agent = build_workflow(model) if args.mode == "team" else build_solo_agent(model)
    result = asyncio.run(run_once(agent, args.request))
    state = result["state"]
    if args.mode == "solo":
        state = dict(state.get("solo_result", {}))
        state.update(drafts=1, stop_reason="single_agent")
    report = state.get("report") or render_report(state)
    print(report)
    print(
        f"\n[{args.mode}] LLM calls: {result['llm_calls']}, "
        f"tokens: {sum(result['tokens'].values())}, time: {result['seconds']} s"
    )
    out = Path("runs") / time.strftime("%Y%m%d_%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.mode}_report.md").write_text(report, encoding="utf-8")
    (out / f"{args.mode}_trace.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"saved: {out}")


if __name__ == "__main__":
    main()
