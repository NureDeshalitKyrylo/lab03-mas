"""Compare the multi-agent workflow with a one-agent baseline on five inputs.

This is a live Gemini experiment. It writes each result incrementally so a
quota/API interruption does not erase already collected rows.
"""

import argparse
import asyncio
import json
import time
from pathlib import Path

from google.adk.models import Gemini
from google.genai import types

from app.agent import MODEL, build_workflow
from app.baseline import build_solo_agent
from app.nodes import format_issues
from run_cli import run_once

ROOT = Path(__file__).resolve().parent


def normalize_state(raw: dict, mode: str) -> dict:
    if mode == "team":
        return raw
    state = dict(raw.get("solo_result", {}))
    state["drafts"] = 1
    state["stop_reason"] = "single_agent"
    return state


def metrics(state: dict, request: dict, result: dict) -> dict:
    draft = state.get("recipe_draft") or {}
    diet = state.get("diet_review") or {}
    method = state.get("method_review") or {}
    return {
        "format_issues": len(format_issues(draft, request)) if draft else None,
        "diet_review_passed": diet.get("passed"),
        "diet_issues": len(diet.get("issues", [])),
        "method_review_passed": method.get("passed"),
        "method_issues": len(method.get("issues", [])),
        "drafts": state.get("drafts"),
        "stop_reason": state.get("stop_reason"),
        "llm_calls": sum(result["llm_calls"].values()),
        "tokens": sum(result["tokens"].values()),
        "seconds": result["seconds"],
    }


async def execute(pause: float) -> list[dict]:
    requests = json.loads((ROOT / "requests.json").read_text(encoding="utf-8"))
    model = Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=1))
    systems = {
        "team": build_workflow(model),
        "solo": build_solo_agent(model),
    }
    results_path = ROOT / "results.json"
    trace_dir = ROOT.parent / "runs" / "experiment"
    trace_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    for item in requests:
        request = item["request"]
        request_text = json.dumps(request, ensure_ascii=False)
        for mode, system in systems.items():
            started = time.perf_counter()
            try:
                result = await run_once(system, request_text)
                state = normalize_state(result["state"], mode)
                row = {
                    "id": item["id"],
                    "mode": mode,
                    "status": "ok",
                    **metrics(state, request, result),
                    "quality_score_0_to_2": None,
                }
                (trace_dir / f"{item['id']}_{mode}.json").write_text(
                    json.dumps(result, ensure_ascii=False, indent=2, default=str),
                    encoding="utf-8",
                )
            except Exception as exc:
                row = {
                    "id": item["id"],
                    "mode": mode,
                    "status": "error",
                    "error_type": type(exc).__name__,
                    "seconds": round(time.perf_counter() - started, 3),
                    "quality_score_0_to_2": None,
                }
            rows.append(row)
            results_path.write_text(
                json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(f"{item['id']} {mode}: {row['status']}", flush=True)
            if pause:
                await asyncio.sleep(pause)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pause", type=float, default=3.0)
    args = parser.parse_args()
    asyncio.run(execute(max(0.0, args.pause)))
    print(f"Saved: {ROOT / 'results.json'}")


if __name__ == "__main__":
    main()
