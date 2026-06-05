"""Shared helper to run the ADK agent for a single prompt and surface the
tool calls + final answer. Used by the spike and the phase demos.
"""

from __future__ import annotations

from google.adk.runners import InMemoryRunner
from google.genai import types

APP = "sivon-seo-agent"
USER = "demo"


async def run(agent, prompt: str, verbose: bool = True) -> tuple[list[str], str]:
    """Run ``agent`` on ``prompt``; return (tool_call_names, final_text)."""
    runner = InMemoryRunner(agent=agent, app_name=APP)
    session = await runner.session_service.create_session(app_name=APP, user_id=USER)
    msg = types.Content(role="user", parts=[types.Part(text=prompt)])

    tool_calls: list[str] = []
    final_text = ""
    async for event in runner.run_async(
        user_id=USER, session_id=session.id, new_message=msg
    ):
        for call in event.get_function_calls() or []:
            tool_calls.append(call.name)
            if verbose:
                print(f"  → {call.name}({dict(call.args or {})})")
        if verbose:
            for resp in event.get_function_responses() or []:
                preview = str(resp.response)[:140].replace("\n", " ")
                print(f"  ← {resp.name}: {preview}…")
        if event.is_final_response() and event.content:
            final_text = "".join(p.text or "" for p in event.content.parts)
    return tool_calls, final_text
