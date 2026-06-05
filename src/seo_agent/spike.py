"""Day-0 go/no-go spike: prove Gemini + ADK + MCP end-to-end.

Runs the root agent, asks it to list GSC properties (which forces one Gemini
turn + one MCP tool call), and asserts that a tool call actually fired and a
grounded final answer came back.

    python -m seo_agent.spike
"""

from __future__ import annotations

import asyncio

from google.adk.runners import InMemoryRunner
from google.genai import types

from .agent import root_agent

APP = "sivon-seo-agent"
USER = "spike"
PROMPT = (
    "List the Google Search Console properties I have access to, then tell me "
    "which one to use as the demo data property and why."
)


async def main() -> int:
    runner = InMemoryRunner(agent=root_agent, app_name=APP)
    session = await runner.session_service.create_session(app_name=APP, user_id=USER)

    msg = types.Content(role="user", parts=[types.Part(text=PROMPT)])

    tool_calls: list[str] = []
    tool_results: list[str] = []
    final_text = ""

    async for event in runner.run_async(
        user_id=USER, session_id=session.id, new_message=msg
    ):
        for call in event.get_function_calls() or []:
            tool_calls.append(call.name)
            print(f"  → tool call: {call.name}({dict(call.args or {})})")
        for resp in event.get_function_responses() or []:
            preview = str(resp.response)[:120].replace("\n", " ")
            tool_results.append(preview)
            print(f"  ← tool result: {preview}…")
        if event.is_final_response() and event.content:
            final_text = "".join(p.text or "" for p in event.content.parts)

    print("\n=== FINAL ANSWER ===")
    print(final_text.strip())

    print("\n=== SPIKE VERDICT ===")
    ok_tool = bool(tool_calls)
    ok_answer = bool(final_text.strip())
    print(f"  Gemini call:   {'OK' if ok_answer else 'FAIL'}")
    print(f"  MCP tool call: {'OK' if ok_tool else 'FAIL'} ({tool_calls})")
    verdict = ok_tool and ok_answer
    print(f"  END-TO-END:    {'🟢 GREEN' if verdict else '🔴 RED'}")
    return 0 if verdict else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
