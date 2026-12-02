# Perspective 4 — Consistency, API, Data & UI

**Contributor:** Shayan Mohammed  
**Focus:** Shared-state commits, REST API surface, data model and Storytelling Studio UI  
**Project:** Consistency-Aware Distributed Multi-Agent Storytelling Cloud  
**Module:** CO4219 / CO7219 — Internet and Cloud Computing

> This README describes the consistency, API, data and UI work contributed by Shayan Mohammed.  
> Related perspectives: Vignesh Murugesan (architecture and GCP platform), Nancy Amalya Amalraj (GCP deployment and operations), Mohammed Alfaz Khadar (multi-agent orchestration).

| # | Perspective | Contributor | File |
|---|---|---|---|
| 1 | Architecture & GCP platform | Vignesh Murugesan | [`01-vignesh-murugesan-gcp-infrastructure.md`](01-vignesh-murugesan-gcp-infrastructure.md) |
| 2 | GCP deployment, scaling, reliability & observability | Nancy Amalya Amalraj | [`02-nancy-amalya-amalraj-gcp-deployment-scaling.md`](02-nancy-amalya-amalraj-gcp-deployment-scaling.md) |
| 3 | Multi-agent AI layer & LangGraph orchestration | Mohammed Alfaz Khadar | [`03-mohammed-alfaz-khadar-multi-agent-orchestration.md`](03-mohammed-alfaz-khadar-multi-agent-orchestration.md) |
| **4** | **Shared-state consistency, API, data & UI** | **Shayan Mohammed** | **this file** |

---

## 1. Scope of this perspective

In scope:

- PostgreSQL story / event data model and Alembic migration.
- Optimistic concurrency (`UPDATE … WHERE version = expected`).
- Agentic revision service boundary: read → call LangGraph → conditional commit.
- FastAPI routes, health/readiness and DB-error → HTTP 503 mapping.
- Storytelling Studio static UI.
- Core API / story-service tests.

Covered elsewhere:

- Research framing and GCP platform → Vignesh Murugesan.
- GKE manifests, HPA, Ingress, load tests → Nancy Amalya Amalraj.
- Agent prompts and LangGraph nodes → Mohammed Alfaz Khadar.

---

## 2. What was implemented

```mermaid
sequenceDiagram
    participant U as User / UI
    participant API as FastAPI
    participant LG as LangGraph
    participant DB as PostgreSQL / Cloud SQL

    U->>API: agentic-revision (expected_version v)
    API->>DB: short read snapshot
    API->>LG: run workflow (outside DB tx)
    LG-->>API: approved + traces
    API->>DB: UPDATE WHERE version = v + INSERT event
    alt match
        API-->>U: committed v+1
    else stale
        API-->>U: HTTP 409
    end
```

### 2.1 Data model

- **`stories`** — `id`, `title`, `content`, `version`, timestamps (canonical state).
- **`story_events`** — append-only history with JSONB provenance payload.

### 2.2 Consistency behaviour

| Rule | Result |
|---|---|
| Conditional version update succeeds | Commit + event in one transaction |
| Version already changed | HTTP **409** Conflict |
| Story missing | HTTP **404** |
| DB unavailable | HTTP **503**; readiness fails so the load balancer drains the pod |
| Approved but incomplete provenance | Refuse commit |

This implements the **commit** half of Versioned Proposal–Critique–Commit (VPCC). It favours **consistency over availability** for authoritative writes (CAP).

### 2.3 API surface

| Endpoint | Purpose |
|---|---|
| `POST /stories` | Create story at version 1 |
| `GET /stories/{id}` | Latest committed story |
| `POST /stories/{id}/revisions` | Manual version-checked revision |
| `POST /stories/{id}/agentic-revisions` | Agents then conditional commit |
| `/health`, `/health/live`, `/health/ready` | Probes used by Deployments / Ingress |
| `/` | Storytelling Studio UI |

---

## 3. Files in this perspective

| Path | Purpose |
|---|---|
| `app/db/models.py`, `app/db/session.py` | ORM + engine/pool |
| `migrations/`, `alembic.ini` | Schema migration |
| `app/services/story_service.py` | Conditional commit |
| `app/services/agent_workflow_service.py` | Read → infer → commit |
| `app/api/main.py`, `app/api/routes/stories.py` | FastAPI app and routes |
| `app/schemas/story.py` | Request/response models |
| `app/static/*` | Storytelling Studio |
| `tests/test_story_service.py`, `tests/test_api_health.py` | Consistency and health tests |

---

## 4. How to exercise this slice

```powershell
Copy-Item .env.example .env
alembic upgrade head
$env:STORY_AGENT_PROVIDER = "mock"
python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --reload
pytest tests/test_story_service.py tests/test_api_health.py -v
```

Manual conflict check: commit once with `expected_version=1`, then repeat → expect HTTP 409.  
On GCP, `load_test.py conflict` stresses the same rule at scale against Cloud SQL.

---

## 5. Interfaces with the other perspectives

| Direction | Interface |
|---|---|
| Platform DB | Cloud SQL private IP, SSL, credentials via Secret Manager |
| Runtime exposure | Probes, migration Job, connection-pool sizing, conflict experiment |
| Workflow result | Proposals, critic evaluation, traces, workflow status |

---

## 6. Limitations

- Single PostgreSQL instance remains a SPOF unless Cloud SQL REGIONAL is enabled.
- Losing writers must retry; there is no automatic merge of competing proposals.
- No authn/authz, no real-time multi-user push.
- VPCC vs simpler policies is a planned experiment under the cloud evidence stream, not a finished result here.

---

## 7. Technologies

PostgreSQL 16, SQLAlchemy, Psycopg, Alembic, FastAPI, Pydantic, Uvicorn, HTML/CSS/JS, Pytest.

---

**Author of this perspective:** Shayan Mohammed — shared-state consistency, API, data and UI.  
**Module:** CO4219 / CO7219 — Internet and Cloud Computing.
