"""HTTP clients used by the LangGraph coordinator to call remote agents."""

from __future__ import annotations

import os

import httpx

from app.agent_services.common import AgentExecutionResponse
from app.agents.provenance import AgentExecutionTrace
from app.agents.resilience import (
    AGENT_RETRY_ATTEMPTS,
    CircuitOpenError,
    agent_circuit_breaker,
    sleep_backoff,
)
from app.agents.schemas import (
    CharacterProposal,
    CriticEvaluation,
    PlotProposal,
)


PLOT_AGENT_URL = os.getenv(
    "PLOT_AGENT_URL",
    "http://storytelling-plot-agent:8000",
).rstrip("/")

CHARACTER_AGENT_URL = os.getenv(
    "CHARACTER_AGENT_URL",
    "http://storytelling-character-agent:8000",
).rstrip("/")

CRITIC_AGENT_URL = os.getenv(
    "CRITIC_AGENT_URL",
    "http://storytelling-critic-agent:8000",
).rstrip("/")

AGENT_REQUEST_TIMEOUT_SECONDS = float(
    os.getenv("AGENT_REQUEST_TIMEOUT_SECONDS", "240")
)

# Low-level transport retries for refused connections while a pod is replaced.
AGENT_CONNECT_RETRIES = int(os.getenv("AGENT_CONNECT_RETRIES", "2"))

# HTTP status codes that are safe to retry (transient infrastructure faults).
_RETRYABLE_STATUS = {408, 425, 429, 500, 502, 503, 504}


def _is_retryable_http_error(exc: httpx.HTTPError) -> bool:
    if isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in _RETRYABLE_STATUS
    return False


def _post_agent(
    *,
    base_url: str,
    endpoint: str,
    payload: dict,
) -> dict:
    """Call one agent with circuit breaking and bounded retries."""

    target = f"{base_url}{endpoint}"
    timeout = httpx.Timeout(AGENT_REQUEST_TIMEOUT_SECONDS, connect=5.0)
    transport = httpx.HTTPTransport(retries=AGENT_CONNECT_RETRIES)
    attempts = max(1, AGENT_RETRY_ATTEMPTS)
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        agent_circuit_breaker.before_call(base_url)

        try:
            with httpx.Client(timeout=timeout, transport=transport) as client:
                response = client.post(target, json=payload)
                response.raise_for_status()
                body = response.json()
        except CircuitOpenError:
            raise
        except httpx.HTTPError as exc:
            last_error = exc
            agent_circuit_breaker.record_failure(base_url)
            if attempt < attempts and _is_retryable_http_error(exc):
                sleep_backoff(attempt)
                continue
            raise RuntimeError(
                f"Agent request failed for {target}: {exc}"
            ) from exc
        except Exception as exc:
            last_error = exc
            agent_circuit_breaker.record_failure(base_url)
            raise RuntimeError(
                f"Agent request failed for {target}: {exc}"
            ) from exc

        agent_circuit_breaker.record_success(base_url)
        return body

    raise RuntimeError(
        f"Agent request failed for {target}: {last_error}"
    )


def _parse_agent_response(
    *,
    response: dict,
    result_type: type,
    expected_agent: str,
):
    """Validate a remote result and its execution provenance."""

    envelope = AgentExecutionResponse[result_type].model_validate(response)
    trace = envelope.trace

    if trace.agent != expected_agent:
        raise ValueError(
            f"Expected {expected_agent} trace, received {trace.agent}."
        )

    if trace.execution_location != "remote":
        raise ValueError(
            "Remote agent returned an invalid execution location."
        )

    return envelope.result, trace


def call_plot_agent(
    *,
    story_title: str,
    current_story: str,
    user_request: str,
) -> tuple[PlotProposal, AgentExecutionTrace]:
    response = _post_agent(
        base_url=PLOT_AGENT_URL,
        endpoint="/propose",
        payload={
            "story_title": story_title,
            "current_story": current_story,
            "user_request": user_request,
        },
    )

    return _parse_agent_response(
        response=response,
        result_type=PlotProposal,
        expected_agent="plot",
    )


def call_character_agent(
    *,
    story_title: str,
    current_story: str,
    user_request: str,
    plot: PlotProposal,
    revision_feedback: list[str] | None = None,
) -> tuple[CharacterProposal, AgentExecutionTrace]:
    response = _post_agent(
        base_url=CHARACTER_AGENT_URL,
        endpoint="/propose",
        payload={
            "story_title": story_title,
            "current_story": current_story,
            "user_request": user_request,
            "plot": plot.model_dump(mode="json"),
            "revision_feedback": revision_feedback or [],
        },
    )

    return _parse_agent_response(
        response=response,
        result_type=CharacterProposal,
        expected_agent="character",
    )


def call_critic_agent(
    *,
    story_title: str,
    current_story: str,
    user_request: str,
    plot: PlotProposal,
    character: CharacterProposal,
) -> tuple[CriticEvaluation, AgentExecutionTrace]:
    response = _post_agent(
        base_url=CRITIC_AGENT_URL,
        endpoint="/evaluate",
        payload={
            "story_title": story_title,
            "current_story": current_story,
            "user_request": user_request,
            "plot": plot.model_dump(mode="json"),
            "character": character.model_dump(mode="json"),
        },
    )

    return _parse_agent_response(
        response=response,
        result_type=CriticEvaluation,
        expected_agent="critic",
    )
