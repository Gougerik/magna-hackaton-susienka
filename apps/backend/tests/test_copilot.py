"""Copilot agent loop with a fake LLM client – CI never needs Ollama (D10)."""

import json
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.ai import agent, tools
from app.ai.agent import MAX_TOOL_ROUNDS, run_chat, system_prompt
from app.ai.client import (
    AssistantTurn,
    LlmError,
    LlmUnavailableError,
    OpenAiLlm,
    ToolRequest,
)
from app.ai.tools import execute_tool, tool_definitions
from app.api.routes import get_llm
from app.data import load_data
from app.domain.models import ChatMessage, ChatRequest, ScenarioParams
from app.engine import pipeline
from app.main import app
from app.settings import Settings

DATA = load_data()


class FakeLlm:
    """Replays scripted turns and records what the agent sent."""

    def __init__(self, *turns: AssistantTurn) -> None:
        self.turns = list(turns)
        self.calls: list[tuple[list[dict[str, Any]], list[dict[str, Any]] | None]] = []

    def complete(self, messages, tools):
        self.calls.append(([dict(m) for m in messages], tools))
        return self.turns.pop(0)


def tool_turn(name: str, arguments: dict[str, Any] | str, call_id: str = "call-1"):
    raw = arguments if isinstance(arguments, str) else json.dumps(arguments)
    return AssistantTurn(content=None, tool_calls=[ToolRequest(call_id, name, raw)])


def answer(text: str) -> AssistantTurn:
    return AssistantTurn(content=text)


def ask(message: str = "Why is G4 critical?", **kwargs) -> ChatRequest:
    return ChatRequest(message=message, **kwargs)


def test_tool_call_result_and_final_answer():
    llm = FakeLlm(
        tool_turn("get_material_policy", {"material": "G4 (2_56)"}),
        answer("G4 (2_56) needs Min 162 pieces."),
    )

    response = run_chat(ask(), llm, DATA)

    expected = next(
        p
        for p in pipeline.material_policies(
            DATA.plan, DATA.bom, DATA.materials, ScenarioParams()
        )
        if p.id == "G4 (2_56)"
    )
    assert response.answer == "G4 (2_56) needs Min 162 pieces."
    [record] = response.tool_calls
    assert record.name == "get_material_policy"
    assert record.arguments == {"material": "G4 (2_56)"}
    assert record.result == expected.model_dump()

    # Second call carries the assistant tool call and the engine result.
    messages, tools = llm.calls[1]
    assert tools == tool_definitions()
    assert messages[-2]["tool_calls"][0]["function"]["name"] == "get_material_policy"
    assert messages[-1] == {
        "role": "tool",
        "tool_call_id": "call-1",
        "content": json.dumps(agent._rounded(expected.model_dump())),
    }
    # The model sees one decimal; the record keeps the exact engine value.
    assert json.loads(messages[-1]["content"])["safety_stock"] == round(
        expected.safety_stock, 1
    )


def test_prompt_has_history_and_answers_in_the_ui_language():
    llm = FakeLlm(answer("Dobrý deň."))
    history = [
        ChatMessage(role="user", content="Ahoj"),
        ChatMessage(role="assistant", content="Ahoj, ako pomôžem?"),
    ]

    run_chat(ask("Čo je G4?", history=history, locale="sk"), llm, DATA)

    messages, _ = llm.calls[0]
    assert messages[0]["role"] == "system"
    assert "Answer in Slovak (not Czech)." in messages[0]["content"]
    assert [m["content"] for m in messages[1:]] == [
        "Ahoj",
        "Ahoj, ako pomôžem?",
        "Čo je G4?",
    ]


def test_locale_defaults_to_english():
    assert ChatRequest(message="Hi").locale == "en"
    assert "Answer in English." in system_prompt("en")
    for scenario in ("standard", "amr_delay", "multi_critical"):
        assert scenario in system_prompt("en")


def test_slovak_prompt_names_the_plant_terms():
    prompt = system_prompt("sk")
    assert "stack = štapeľ" in prompt
    assert "slack = rezerva" in prompt
    assert "štapeľ" not in system_prompt("en")


def test_stops_after_max_tool_rounds_and_asks_for_an_answer():
    rounds = [
        tool_turn("what_if", {"jph": 55 + i}, f"call-{i}")
        for i in range(MAX_TOOL_ROUNDS)
    ]
    llm = FakeLlm(*rounds, answer("Done."))

    response = run_chat(ask("What if JPH goes up?"), llm, DATA)

    assert response.answer == "Done."
    assert len(response.tool_calls) == MAX_TOOL_ROUNDS
    assert len(llm.calls) == MAX_TOOL_ROUNDS + 1
    assert llm.calls[-1][1] is None  # no tools offered for the final answer


def test_bad_arguments_become_an_error_result():
    llm = FakeLlm(
        tool_turn("get_material_policy", "{not json"),
        tool_turn("no_such_tool", {}, "call-2"),
        answer("Sorry."),
    )

    response = run_chat(ask(), llm, DATA)

    first, second = response.tool_calls
    assert first.arguments == {}
    assert "JSON object" in first.result["error"]
    assert "Unknown tool" in second.result["error"]
    assert json.loads(llm.calls[2][0][-1]["content"]) == second.result


def test_repeated_call_runs_the_engine_once(monkeypatch):
    runs: list[str] = []

    def counting(name, arguments, data):
        runs.append(name)
        return {"stockouts": 0}

    monkeypatch.setattr(agent, "execute_tool", counting)
    call = {"scenario_id": "standard"}
    llm = FakeLlm(
        AssistantTurn(
            content=None,
            tool_calls=[
                ToolRequest("a", "simulate_scenario", json.dumps(call)),
                ToolRequest("b", "simulate_scenario", json.dumps(call)),
            ],
        ),
        answer("No stock-outs."),
    )

    response = run_chat(ask(), llm, DATA)

    assert runs == ["simulate_scenario"]
    assert len(response.tool_calls) == 2


def test_think_block_is_removed_and_empty_answer_falls_back():
    assert (
        run_chat(ask(), FakeLlm(answer("<think>hmm</think>\nG4 is fine.")), DATA).answer
        == "G4 is fine."
    )
    assert run_chat(ask(locale="sk"), FakeLlm(answer("")), DATA).answer.startswith(
        "Nepodarilo"
    )


def test_tool_schemas_are_flat():
    tools = tool_definitions()
    dumped = json.dumps(tools)

    assert [t["function"]["name"] for t in tools] == [
        "get_material_policy",
        "simulate_scenario",
        "what_if",
    ]
    for keyword in ("anyOf", "oneOf", "allOf", "$ref", "$defs"):
        assert keyword not in dumped
    for tool in tools:
        parameters = tool["function"]["parameters"]
        assert parameters["type"] == "object"
        for schema in parameters["properties"].values():
            assert schema["type"] in {"string", "number"}


def test_material_lookup_by_family_and_ambiguity():
    assert execute_tool("get_material_policy", {"material": "g1"}, DATA)["id"] == (
        "G1 (2_XX)"
    )
    ambiguous = execute_tool("get_material_policy", {"material": "G4"}, DATA)
    assert ambiguous["candidates"] == ["G4 (2_56)", "G4 (2_46)"]
    assert "again with one id" in ambiguous["hint"]
    assert "`candidates`" in system_prompt("en")
    unknown = execute_tool("get_material_policy", {"material": "XYZ"}, DATA)
    assert unknown["error"] == "Unknown material 'XYZ'"
    assert "G4 (2_56)" in unknown["candidates"]


def test_material_policy_uses_jph_and_amr_delay():
    base = execute_tool("get_material_policy", {"material": "G4 (2_56)"}, DATA)
    delayed = execute_tool(
        "get_material_policy",
        {"material": "G4 (2_56)", "jph": 60, "amr_delay_s": 300},
        DATA,
    )
    assert delayed["lead_time_s"] == base["lead_time_s"] + 300
    assert delayed["demand_per_h"] > base["demand_per_h"]


def test_simulate_scenario_reports_the_critical_material():
    result = execute_tool("simulate_scenario", {"scenario_id": "below_trigger"}, DATA)

    assert result["scenario_id"] == "below_trigger"
    assert result["line_stop_risks"] >= 1
    assert result["min_slack_s"] < 0
    assert result["critical_materials"][0]["material"] == "G4 (2_56)"
    assert (
        "Unknown scenario"
        in execute_tool("simulate_scenario", {"scenario_id": "nope"}, DATA)["error"]
    )


def test_what_if_returns_kpis_and_supermarket_size():
    result = execute_tool("what_if", {"jph": 60, "amr_delay_s": None}, DATA)
    supermarket = pipeline.supermarket(
        DATA.plan, DATA.bom, DATA.materials, ScenarioParams(jph=60)
    )

    assert list(result)[:6] == [
        "stockouts",
        "line_stop_risks",
        "min_slack_s",
        "amr_fleet",
        "positions",
        "area_m2",
    ]
    assert result["positions"] == supermarket.positions
    assert result["params"] == {"jph": 60, "availability": 0.995, "amr_delay_s": 0}
    assert "availability" in execute_tool("what_if", {"availability": 2}, DATA)["error"]


def test_engine_failure_becomes_a_tool_error(monkeypatch):
    def broken(*args, **kwargs):
        raise ZeroDivisionError("division by zero")

    monkeypatch.setattr(tools.pipeline, "simulation", broken)

    result = execute_tool("what_if", {"jph": 60}, DATA)

    assert result == {"error": "what_if failed inside the engine (ZeroDivisionError)"}


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_chat_endpoint_runs_the_agent(client):
    app.dependency_overrides[get_llm] = lambda: FakeLlm(
        tool_turn("simulate_scenario", {"scenario_id": "standard"}),
        answer("No stock-outs in the standard week."),
    )

    response = client.post(
        "/api/chat", json={"message": "Any stock-outs?", "locale": "en"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "No stock-outs in the standard week."
    assert body["tool_calls"][0]["name"] == "simulate_scenario"
    assert body["tool_calls"][0]["result"]["stockouts"] == 0


@pytest.mark.parametrize(
    ("error", "status"),
    [(LlmUnavailableError("LLM is unreachable"), 503), (LlmError("boom"), 502)],
)
def test_chat_endpoint_maps_llm_errors(client, error, status):
    class Failing:
        def complete(self, messages, tools):
            raise error

    app.dependency_overrides[get_llm] = Failing

    response = client.post("/api/chat", json={"message": "Hi"})

    assert response.status_code == status
    assert response.json() == {"detail": str(error)}


def test_chat_rejects_unknown_locale(client):
    response = client.post("/api/chat", json={"message": "Hi", "locale": "de"})
    assert response.status_code == 422


def test_openai_client_reports_unreachable_llm():
    llm = OpenAiLlm(Settings(llm_base_url="http://127.0.0.1:9/v1", llm_timeout_s=2))

    with pytest.raises(LlmUnavailableError, match="ollama serve"):
        llm.complete([{"role": "user", "content": "Hi"}], None)


def test_openai_client_maps_tool_calls(monkeypatch):
    llm = OpenAiLlm(Settings())
    sent: dict[str, Any] = {}
    message = SimpleNamespace(
        content=None,
        tool_calls=[
            SimpleNamespace(
                id="c1",
                type="function",
                function=SimpleNamespace(name="what_if", arguments='{"jph": 60}'),
            )
        ],
    )

    def create(**kwargs):
        sent.update(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    monkeypatch.setattr(llm._client.chat.completions, "create", create)

    turn = llm.complete([{"role": "user", "content": "60 JPH?"}], tool_definitions())

    assert turn == AssistantTurn(
        content=None, tool_calls=[ToolRequest("c1", "what_if", '{"jph": 60}')]
    )
    assert sent["model"] == Settings().llm_model
    assert len(sent["tools"]) == 3
    assert sent["extra_body"] == {"reasoning_effort": "none"}


def test_openai_client_omits_empty_reasoning_effort(monkeypatch):
    llm = OpenAiLlm(Settings(llm_reasoning_effort=""))
    sent: dict[str, Any] = {}
    message = SimpleNamespace(content="ok", tool_calls=None)

    def create(**kwargs):
        sent.update(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    monkeypatch.setattr(llm._client.chat.completions, "create", create)

    assert llm.complete([{"role": "user", "content": "Hi"}], None).content == "ok"
    assert sent["extra_body"] is None
