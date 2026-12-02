import httpx
import pytest

from app.agents.resilience import CircuitBreaker, CircuitOpenError
import app.agents.remote_agents as remote_agents


def test_circuit_opens_after_consecutive_failures():
    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=60)

    breaker.record_failure("http://agent")
    breaker.before_call("http://agent")  # still closed

    breaker.record_failure("http://agent")
    with pytest.raises(CircuitOpenError):
        breaker.before_call("http://agent")


def test_circuit_closes_after_success():
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=60)
    breaker.record_failure("http://agent")

    with pytest.raises(CircuitOpenError):
        breaker.before_call("http://agent")

    # Force half-open by clearing the open window.
    breaker._states["http://agent"].opened_until = 0
    breaker.record_success("http://agent")
    breaker.before_call("http://agent")


def test_remote_agent_retries_transient_status(monkeypatch):
    monkeypatch.setattr(remote_agents, "AGENT_RETRY_ATTEMPTS", 2)
    monkeypatch.setattr(remote_agents, "AGENT_CONNECT_RETRIES", 0)
    monkeypatch.setattr(remote_agents, "sleep_backoff", lambda attempt: None)
    monkeypatch.setattr(
        remote_agents.agent_circuit_breaker,
        "before_call",
        lambda target: None,
    )
    monkeypatch.setattr(
        remote_agents.agent_circuit_breaker,
        "record_success",
        lambda target: None,
    )
    monkeypatch.setattr(
        remote_agents.agent_circuit_breaker,
        "record_failure",
        lambda target: None,
    )

    calls = {"n": 0}

    class FakeResponse:
        def __init__(self, status_code, payload=None):
            self.status_code = status_code
            self._payload = payload or {}

        def raise_for_status(self):
            if self.status_code >= 400:
                request = httpx.Request("POST", "http://agent/propose")
                response = httpx.Response(self.status_code, request=request)
                raise httpx.HTTPStatusError(
                    "error",
                    request=request,
                    response=response,
                )

        def json(self):
            return self._payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, json):
            calls["n"] += 1
            if calls["n"] == 1:
                return FakeResponse(503)
            return FakeResponse(
                200,
                {
                    "result": {
                        "central_conflict": "A missing chart threatens the voyage.",
                        "proposed_events": [
                            "The crew finds a damaged chart.",
                            "They verify it against a second instrument.",
                        ],
                        "causal_logic": "Verification rules out a display fault.",
                        "unresolved_questions": [],
                    },
                    "trace": {
                        "agent": "plot",
                        "provider": "mock",
                        "model": None,
                        "execution_location": "remote",
                        "duration_ms": 12.0,
                    },
                },
            )

    monkeypatch.setattr(remote_agents.httpx, "Client", FakeClient)

    proposal, trace = remote_agents.call_plot_agent(
        story_title="Test",
        current_story="A storm approaches.",
        user_request="Continue carefully.",
    )

    assert calls["n"] == 2
    assert proposal.central_conflict.startswith("A missing chart")
    assert trace.agent == "plot"
