"""Copilot agent loop: model picks engine tools, backend runs them, model explains (D8)."""

import json
import logging
import re
from typing import Any

from app.ai.client import LlmClient
from app.ai.tools import execute_tool, tool_definitions
from app.data import Dataset
from app.domain.models import ChatRequest, ChatResponse, ToolCallRecord
from app.scenarios import load_scenarios

logger = logging.getLogger(__name__)

MAX_TOOL_ROUNDS = 4
LANGUAGES = {"sk": "Slovak (not Czech)", "en": "English"}
# Plant terms the answer must use; 8B models otherwise echo field names or translate
# "stack" literally as "stĺpec" (column).
GLOSSARY = {
    "sk": "stack = štapeľ (plural štaple, never stĺpec), slack = rezerva, \
safety stock = poistná zásoba, lead time = čas doplnenia, line-stop risk = riziko zastavenia \
linky, changeover = prestavba, request = požiadavka",
    "en": "stack, slack, safety stock, lead time, line-stop risk, changeover, request",
}
FALLBACK_ANSWER = {
    "sk": "Nepodarilo sa mi pripraviť odpoveď. Skúste otázku preformulovať.",
    "en": "I could not produce an answer. Please rephrase the question.",
}
THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)


def system_prompt(locale: str) -> str:
    """English prompt (8B models follow it best); answers in the UI language (D7a)."""
    scenarios = "\n".join(f"- {s.id}: {s.description}" for s in load_scenarios())
    return f"""You are the logistics copilot of the new line-side supermarket for assembly Line 2 \
in a gearbox plant. An AMR (autonomous mobile robot) brings stacks of material from the existing \
supermarket; Min/Max, safety stock, stacks and the AMR request priority come from the calculation \
engine.

Rules:
- Every number must come from a tool result. Never estimate or invent numbers; call a tool instead.
- get_material_policy: Min, Max, safety stock and lead time of one material.
- simulate_scenario: week simulation of a predefined test scenario.
- what_if: the bundled plan with a different line rate (JPH), availability or AMR delay.
- Units in tool results: *_s are seconds (say minutes in the answer), quantities are pieces, \
area is m². slack_s < 0 means a line-stop risk.
- If a tool returns an error, fix the arguments or explain the problem.
- A material family such as G4 has one material per variant: if a tool returns `candidates`, \
call it again with the fitting id (or each of them) instead of asking the user.
- Explain only with facts from tool results; never guess causes such as demand surges. "Why is X \
critical?" → call get_material_policy and simulate_scenario with below_trigger in the same \
turn, then say its Min, safety stock and lead time and, from the simulation, its lowest slack \
and request priority when it is found low.
- Never write field names from tool results (nothing with an underscore such as min_slack_s, \
lead_time_s or stacks_full). Use these terms: {GLOSSARY.get(locale, GLOSSARY["en"])}.
- Give times in minutes, never in seconds.
- Answer in at most 5 short sentences and name the numbers you used.

Test scenarios:
{scenarios}

Answer in {LANGUAGES.get(locale, "English")}.
/no_think"""  # thinking is switched off via `reasoning_effort`; kept for other qwen3 hosts


def _clean(content: str | None) -> str:
    return THINK_BLOCK.sub("", content or "").strip()


def _rounded(value: Any) -> Any:
    """Floats to one decimal for the model – an 8B model misreads long fractions."""
    if isinstance(value, float):
        return round(value, 1)
    if isinstance(value, dict):
        return {key: _rounded(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_rounded(item) for item in value]
    return value


def _parse_arguments(raw: str) -> dict[str, Any] | None:
    try:
        arguments = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return None
    return arguments if isinstance(arguments, dict) else None


def run_chat(request: ChatRequest, llm: LlmClient, data: Dataset) -> ChatResponse:
    """At most `MAX_TOOL_ROUNDS` rounds of tool calls, then a final answer without tools."""
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt(request.locale)},
        *(message.model_dump() for message in request.history),
        {"role": "user", "content": request.message},
    ]
    tools = tool_definitions()
    records: list[ToolCallRecord] = []
    results: dict[tuple[str, str], dict[str, Any]] = {}

    for _ in range(MAX_TOOL_ROUNDS):
        turn = llm.complete(messages, tools)
        if not turn.tool_calls:
            return ChatResponse(
                answer=_clean(turn.content) or FALLBACK_ANSWER[request.locale],
                tool_calls=records,
            )
        messages.append(
            {
                "role": "assistant",
                "content": turn.content or "",
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {"name": call.name, "arguments": call.arguments},
                    }
                    for call in turn.tool_calls
                ],
            }
        )
        for call in turn.tool_calls:
            arguments = _parse_arguments(call.arguments)
            if arguments is None:
                result: dict[str, Any] = {"error": "Arguments must be a JSON object"}
            else:
                # The same call within one question is answered from the first run.
                key = (call.name, json.dumps(arguments, sort_keys=True))
                if key not in results:
                    results[key] = execute_tool(call.name, arguments, data)
                result = results[key]
            logger.info("Copilot tool %s(%s)", call.name, call.arguments)
            records.append(
                ToolCallRecord(name=call.name, arguments=arguments or {}, result=result)
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(_rounded(result)),
                }
            )

    # Tool budget spent: ask for the answer from the results gathered so far.
    turn = llm.complete(messages, None)
    return ChatResponse(
        answer=_clean(turn.content) or FALLBACK_ANSWER[request.locale],
        tool_calls=records,
    )
