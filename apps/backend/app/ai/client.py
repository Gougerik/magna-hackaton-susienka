"""LLM access behind a tiny interface so the agent loop can be tested with a fake client."""

from dataclasses import dataclass, field
from typing import Any, Protocol

import openai

from app.settings import Settings


@dataclass(frozen=True)
class ToolRequest:
    """A tool call the model asked for; `arguments` is the raw JSON string."""

    id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class AssistantTurn:
    content: str | None
    tool_calls: list[ToolRequest] = field(default_factory=list)


class LlmUnavailableError(RuntimeError):
    """LLM endpoint unreachable or model missing – the API answers 503."""


class LlmError(RuntimeError):
    """LLM endpoint answered with an error – the API answers 502."""


class LlmClient(Protocol):
    def complete(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None
    ) -> AssistantTurn: ...


class OpenAiLlm:
    """OpenAI-compatible chat completions (Ollama by default, D8); no streaming (D9)."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.llm_base_url
        self._model = settings.llm_model
        self._extra_body = (
            {"reasoning_effort": settings.llm_reasoning_effort}
            if settings.llm_reasoning_effort
            else None
        )
        self._client = openai.OpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            timeout=settings.llm_timeout_s,
            max_retries=0,
        )

    def complete(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None
    ) -> AssistantTurn:
        options: dict[str, Any] = {"tools": tools} if tools else {}
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                extra_body=self._extra_body,
                **options,
            )
        except openai.APIConnectionError as exc:  # includes timeouts
            raise LlmUnavailableError(
                f"LLM at {self._base_url} is unreachable – start Ollama (`ollama serve`)"
            ) from exc
        except openai.NotFoundError as exc:
            raise LlmUnavailableError(
                f"Model '{self._model}' is not available – run `ollama pull {self._model}`"
            ) from exc
        except openai.APIError as exc:
            raise LlmError(f"LLM request failed: {exc}") from exc

        message = response.choices[0].message
        return AssistantTurn(
            content=message.content,
            tool_calls=[
                ToolRequest(call.id, call.function.name, call.function.arguments)
                for call in message.tool_calls or []
                if call.type == "function"
            ],
        )
