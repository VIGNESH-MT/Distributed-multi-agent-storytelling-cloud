from uuid import uuid4

import pytest

import app.services.agent_workflow_service as workflow
from app.agents.schemas import (
    CharacterProposal,
    CriticEvaluation,
    PlotProposal,
)
from app.services.story_service import StoryVersionConflictError


def _approved_result():
    return {
        "plot_proposal": PlotProposal(
            central_conflict="The crew must verify the anomaly.",
            proposed_events=[
                "They record a baseline reading.",
                "They isolate the subsystem.",
            ],
            causal_logic="Independent verification rules out a display error.",
        ),
        "character_proposal": CharacterProposal(
            character_developments=["Mira becomes more decisive."],
            dialogue=['Mira said, "We check the evidence first."'],
            motivations=["Mira wants a reliable answer."],
            proposed_story_continuation=(
                "Mira recorded the baseline and isolated the subsystem."
            ),
        ),
        "critic_evaluation": CriticEvaluation(
            approved=True,
            coherence_score=88,
            explanation="The continuation is coherent and commit-ready.",
        ),
        "revision_attempts": 0,
        "critic_evaluations": 1,
        "agent_traces": [
            {
                "agent": "plot",
                "provider": "mock",
                "model": None,
                "execution_location": "local",
                "duration_ms": 1.0,
            },
            {
                "agent": "character",
                "provider": "mock",
                "model": None,
                "execution_location": "local",
                "duration_ms": 1.0,
            },
            {
                "agent": "critic",
                "provider": "mock",
                "model": None,
                "execution_location": "local",
                "duration_ms": 1.0,
            },
        ],
        "trace_coverage": "complete",
        "workflow_status": "approved",
    }


class FakeSession:
    def begin(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_commit_conflict_triggers_one_rebase(monkeypatch):
    story_id = uuid4()
    monkeypatch.setattr(workflow, "AGENTIC_CONFLICT_REBASE_ATTEMPTS", 1)

    snapshots = [
        {"id": story_id, "title": "T", "content": "A", "version": 1},
        {"id": story_id, "title": "T", "content": "A\n\nB", "version": 2},
        {"id": story_id, "title": "T", "content": "A\n\nB", "version": 2},
    ]

    monkeypatch.setattr(
        workflow,
        "_read_story_snapshot",
        lambda session, sid: snapshots.pop(0),
    )
    monkeypatch.setattr(
        workflow,
        "run_story_workflow",
        lambda **kwargs: _approved_result(),
    )

    commits = {"n": 0}

    def fake_commit(session, **kwargs):
        commits["n"] += 1
        if commits["n"] == 1:
            raise StoryVersionConflictError("stale")
        return kwargs["expected_version"] + 1

    monkeypatch.setattr(workflow, "commit_story_revision", fake_commit)

    result = workflow.execute_agentic_revision(
        FakeSession(),
        story_id=story_id,
        expected_version=1,
        user_request="Continue the story carefully.",
    )

    assert result["status"] == "committed"
    assert result["conflict_rebases"] == 1
    assert result["committed_version"] == 3
    assert commits["n"] == 2


def test_rebase_budget_exhausted_raises(monkeypatch):
    story_id = uuid4()
    monkeypatch.setattr(workflow, "AGENTIC_CONFLICT_REBASE_ATTEMPTS", 0)

    monkeypatch.setattr(
        workflow,
        "_read_story_snapshot",
        lambda session, sid: {
            "id": story_id,
            "title": "T",
            "content": "A",
            "version": 1,
        },
    )
    monkeypatch.setattr(
        workflow,
        "run_story_workflow",
        lambda **kwargs: _approved_result(),
    )

    def always_conflict(session, **kwargs):
        raise StoryVersionConflictError("stale")

    monkeypatch.setattr(workflow, "commit_story_revision", always_conflict)

    with pytest.raises(StoryVersionConflictError):
        workflow.execute_agentic_revision(
            FakeSession(),
            story_id=story_id,
            expected_version=1,
            user_request="Continue the story carefully.",
        )
