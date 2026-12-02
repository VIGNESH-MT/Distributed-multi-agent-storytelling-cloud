"""Agentic revision workflow with optimistic concurrency and conflict rebase."""

from __future__ import annotations

import os
from typing import Any
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.agents.graph import run_story_workflow
from app.agents.provenance import AgentExecutionTrace
from app.db.models import Story
from app.services.story_service import (
    StoryNotFoundError,
    StoryVersionConflictError,
    commit_story_revision,
)


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return int(raw)


# Extra full workflow attempts after a commit-time version conflict.
# 0 = reject immediately (classic OCC). 1 = one rebase onto the latest story.
AGENTIC_CONFLICT_REBASE_ATTEMPTS = max(
    0,
    _env_int("AGENTIC_CONFLICT_REBASE_ATTEMPTS", 1),
)


def _read_story_snapshot(session: Session, story_id: UUID) -> dict[str, Any]:
    story = session.get(Story, story_id)

    if story is None:
        session.rollback()
        raise StoryNotFoundError(f"Story {story_id} does not exist.")

    snapshot = {
        "id": story.id,
        "title": story.title,
        "content": story.content,
        "version": story.version,
    }
    session.rollback()
    return snapshot


def _build_provenance(
    *,
    base_version: int,
    result: dict[str, Any],
    conflict_rebases: int,
) -> dict[str, Any]:
    critic = result["critic_evaluation"]

    expected_agents = ["plot"] + (
        ["character", "critic"] * result["critic_evaluations"]
    )

    try:
        validated_traces = [
            AgentExecutionTrace.model_validate(trace)
            for trace in result.get("agent_traces", [])
        ]
        observed_agents = [trace.agent for trace in validated_traces]
        trace_complete = (
            result.get("trace_coverage") == "complete"
            and observed_agents == expected_agents
            and result["revision_attempts"]
            == result["critic_evaluations"] - 1
        )
    except (ValidationError, TypeError, ValueError):
        validated_traces = []
        trace_complete = False

    return {
        "workflow": "langgraph_proposal_critique_revision",
        "base_version": base_version,
        "conflict_rebases": conflict_rebases,
        "critic_evaluations": result["critic_evaluations"],
        "revision_attempts": result["revision_attempts"],
        "trace_coverage": "complete" if trace_complete else "incomplete",
        "agent_traces": [
            trace.model_dump(mode="json") for trace in validated_traces
        ],
        "critic_evaluation": critic.model_dump(mode="json"),
        "plot_proposal": result["plot_proposal"].model_dump(mode="json"),
        "character_proposal": result["character_proposal"].model_dump(
            mode="json"
        ),
        "trace_complete": trace_complete,
    }


def _run_one_attempt(
    session: Session,
    *,
    story_id: UUID,
    expected_version: int,
    user_request: str,
    conflict_rebases: int,
) -> dict[str, Any]:
    snapshot = _read_story_snapshot(session, story_id)

    if snapshot["version"] != expected_version:
        raise StoryVersionConflictError(
            f"Expected version {expected_version}, "
            f"but the story is currently at version "
            f"{snapshot['version']}."
        )

    # Model inference runs outside a database transaction.
    result = run_story_workflow(
        story_title=snapshot["title"],
        current_story=snapshot["content"],
        user_request=user_request,
    )

    critic = result["critic_evaluation"]
    provenance = _build_provenance(
        base_version=expected_version,
        result=result,
        conflict_rebases=conflict_rebases,
    )
    trace_complete = provenance.pop("trace_complete")

    if result["workflow_status"] == "approved" and not trace_complete:
        raise ValueError(
            "Approved revision cannot be committed because "
            "execution provenance is incomplete."
        )

    if result["workflow_status"] != "approved":
        return {
            "story_id": story_id,
            "status": "rejected",
            "base_version": expected_version,
            "committed_version": None,
            "critic_score": critic.coherence_score,
            "critic_evaluations": result["critic_evaluations"],
            "revision_attempts": result["revision_attempts"],
            "conflict_rebases": conflict_rebases,
            "provenance": provenance,
        }

    continuation = (
        result["character_proposal"].proposed_story_continuation.strip()
    )
    if not continuation:
        raise ValueError("The approved story continuation is empty.")

    new_content = (
        f'{snapshot["content"].rstrip()}\n\n{continuation}'
        if snapshot["content"].strip()
        else continuation
    )

    with session.begin():
        committed_version = commit_story_revision(
            session,
            story_id=story_id,
            expected_version=expected_version,
            new_content=new_content,
            agent_id="langgraph-coordinator",
            event_payload=provenance,
        )

    return {
        "story_id": story_id,
        "status": "committed",
        "base_version": expected_version,
        "committed_version": committed_version,
        "critic_score": critic.coherence_score,
        "critic_evaluations": result["critic_evaluations"],
        "revision_attempts": result["revision_attempts"],
        "conflict_rebases": conflict_rebases,
        "provenance": provenance,
    }


def execute_agentic_revision(
    session: Session,
    *,
    story_id: UUID,
    expected_version: int,
    user_request: str,
) -> dict[str, Any]:
    """Generate, evaluate and conditionally commit an agentic revision.

    If another writer commits between proposal and commit, the workflow can
    rebase onto the latest canonical version and retry a bounded number of
    times (AGENTIC_CONFLICT_REBASE_ATTEMPTS).
    """

    if not user_request.strip():
        raise ValueError("User request cannot be empty.")

    version = expected_version
    rebases = 0

    while True:
        try:
            return _run_one_attempt(
                session,
                story_id=story_id,
                expected_version=version,
                user_request=user_request,
                conflict_rebases=rebases,
            )
        except StoryVersionConflictError:
            if rebases >= AGENTIC_CONFLICT_REBASE_ATTEMPTS:
                raise

            # Rebase: read the latest committed version and re-run the agents.
            latest = _read_story_snapshot(session, story_id)
            version = latest["version"]
            rebases += 1
