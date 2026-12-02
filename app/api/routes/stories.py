import asyncio
import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.agents.resilience import CircuitOpenError
from app.db.models import Story
from app.db.session import SessionLocal
from app.schemas.story import (
    AgenticRevisionRequest,
    AgenticRevisionResponse,
    StoryCreate,
    StoryResponse,
    StoryRevisionRequest,
    StoryRevisionResponse,
)
from app.services.agent_workflow_service import execute_agentic_revision
from app.services.story_service import (
    StoryNotFoundError,
    StoryVersionConflictError,
    commit_story_revision,
)


router = APIRouter(prefix="/stories", tags=["stories"])


def get_db():
    """Provide one database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post(
    "",
    response_model=StoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_story(
    request: StoryCreate,
    db: Session = Depends(get_db),
):
    """Create a new story at version 1."""
    story = Story(
        title=request.title,
        content=request.initial_content,
        version=1,
    )

    with db.begin():
        db.add(story)
        db.flush()
        db.refresh(story)

    return story


@router.get(
    "/{story_id}",
    response_model=StoryResponse,
)
def get_story(
    story_id: UUID,
    db: Session = Depends(get_db),
):
    """Retrieve the latest committed story."""
    story = db.get(Story, story_id)

    if story is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story not found.",
        )

    return story


@router.get("/{story_id}/stream")
async def stream_story(story_id: UUID):
    """Server-Sent Events feed of canonical story updates.

    Clients receive an initial snapshot, then an event whenever the
    committed version changes. Poll interval is short so concurrent
    browsers stay aligned without WebSockets.
    """

    def _load() -> Story | None:
        db = SessionLocal()
        try:
            return db.get(Story, story_id)
        finally:
            db.close()

    story = await asyncio.to_thread(_load)
    if story is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story not found.",
        )

    async def event_generator():
        last_version: int | None = None

        while True:
            current = await asyncio.to_thread(_load)
            if current is None:
                payload = {"type": "deleted", "story_id": str(story_id)}
                yield f"event: deleted\ndata: {json.dumps(payload)}\n\n"
                break

            if last_version != current.version:
                last_version = current.version
                payload = {
                    "type": "story",
                    "id": str(current.id),
                    "title": current.title,
                    "content": current.content,
                    "version": current.version,
                    "updated_at": current.updated_at.isoformat(),
                }
                yield f"event: story\ndata: {json.dumps(payload)}\n\n"

            yield ": keepalive\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post(
    "/{story_id}/revisions",
    response_model=StoryRevisionResponse,
)
def revise_story(
    story_id: UUID,
    request: StoryRevisionRequest,
    db: Session = Depends(get_db),
):
    """Commit a manual revision with version protection."""
    try:
        with db.begin():
            committed_version = commit_story_revision(
                db,
                story_id=story_id,
                expected_version=request.expected_version,
                new_content=request.new_content,
                agent_id=request.agent_id,
                event_payload=request.event_payload,
            )

    except StoryVersionConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except StoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return StoryRevisionResponse(
        story_id=story_id,
        committed_version=committed_version,
        status="committed",
    )


@router.post(
    "/{story_id}/agentic-revisions",
    response_model=AgenticRevisionResponse,
)
def create_agentic_revision(
    story_id: UUID,
    request: AgenticRevisionRequest,
    db: Session = Depends(get_db),
):
    """Generate, critique and conditionally commit an agentic revision."""

    try:
        result = execute_agentic_revision(
            db,
            story_id=story_id,
            expected_version=request.expected_version,
            user_request=request.user_request,
        )

    except StoryVersionConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except StoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except CircuitOpenError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
            headers={"Retry-After": "30"},
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return AgenticRevisionResponse(**result)
