import urllib.request
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.settings import get_settings

router = APIRouter(tags=["health"])


class Health(BaseModel):
    status: Literal["ok"]
    ollama: Literal["reachable", "unreachable"]


def ollama_reachable(base_url: str, timeout: float = 1.0) -> bool:
    """True when the OpenAI-compatible endpoint answers `GET /models`."""
    try:
        with urllib.request.urlopen(
            f"{base_url.rstrip('/')}/models", timeout=timeout
        ) as resp:
            return resp.status == 200
    except OSError:
        return False


@router.get("/health", operation_id="getHealth")
def health() -> Health:
    reachable = ollama_reachable(get_settings().llm_base_url)
    return Health(status="ok", ollama="reachable" if reachable else "unreachable")
