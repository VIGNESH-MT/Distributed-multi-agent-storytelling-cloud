# Perspective 3 — Multi-Agent AI & LangGraph Orchestration

**Contributor:** Mohammed Alfaz Khadar  
**Focus:** Specialised agent logic and LangGraph workflow implementation  
**Project:** Consistency-Aware Distributed Multi-Agent Storytelling Cloud  
**Module:** CO4219 / CO7219 — Internet and Cloud Computing

> This README describes the multi-agent AI and LangGraph work contributed by Mohammed Alfaz Khadar.  
> Related perspectives: Vignesh Murugesan (architecture and GCP platform), Nancy Amalya Amalraj (GCP deployment and operations), Shayan Mohammed (consistency, API and data).

| # | Perspective | Contributor | File |
|---|---|---|---|
| 1 | Architecture & GCP platform | Vignesh Murugesan | [`01-vignesh-murugesan-gcp-infrastructure.md`](01-vignesh-murugesan-gcp-infrastructure.md) |
| 2 | GCP deployment, scaling, reliability & observability | Nancy Amalya Amalraj | [`02-nancy-amalya-amalraj-gcp-deployment-scaling.md`](02-nancy-amalya-amalraj-gcp-deployment-scaling.md) |
| **3** | **Multi-agent AI layer & LangGraph orchestration** | **Mohammed Alfaz Khadar** | **this file** |
| 4 | Shared-state consistency, API, data & UI | Shayan Mohammed | [`04-shayan-mohammed-consistency-api-data.md`](04-shayan-mohammed-consistency-api-data.md) |

---

## 1. Scope of this perspective

In scope:

- Plot, Character and Critic agent behaviour and prompts.
- Pydantic structured outputs.
- LangGraph workflow sequencing and bounded revision loop.
- Local vs remote agent execution clients.
- Gemini / mock provider switch and execution provenance traces.

Covered elsewhere:

- GCP platform and research framing → Vignesh Murugesan.
- Kubernetes deploy, HPA, load tests, monitoring → Nancy Amalya Amalraj.
- Database commits, REST API and UI → Shayan Mohammed.

---

## 2. What was implemented

```mermaid
flowchart LR
    REQ["Story snapshot + user request"] --> LG["LangGraph"]
    LG --> P["Plot"] --> C["Character"] --> R["Critic"]
    R -->|revise ≤ 2| C
    R -->|approved / rejected| OUT["Result + traces → commit layer"]
```

| Agent | Responsibility | Output schema |
|---|---|---|
| Plot | Conflict, causal events | `PlotProposal` |
| Character | Motivation, dialogue, continuation | `CharacterProposal` |
| Critic | Coherence score, approve/reject, revision instructions | `CriticEvaluation` |

**Workflow properties:**

- Max **2** revision attempts (always terminates).
- Critic feedback returns to the Character Agent.
- `AGENT_EXECUTION_MODE=local|remote` — remote mode is used on GKE.
- `STORY_AGENT_PROVIDER=gemini|mock` — mock supports synthetic scaling experiments.

**Provenance:** every call records `agent`, `provider`, `model`, `execution_location`, `duration_ms`. Incomplete provenance blocks an approved commit at the persistence boundary.

---

## 3. Files in this perspective

| Path | Purpose |
|---|---|
| `app/agents/graph.py` | LangGraph state, nodes, revision limit, traces |
| `app/agents/story_agents.py` | Gemini prompts + provider switch |
| `app/agents/mock_story_agents.py` | Deterministic mock agents + optional CPU burn |
| `app/agents/model.py` | Gemini model factory |
| `app/agents/schemas.py` | Structured proposal / evaluation models |
| `app/agents/remote_agents.py` | HTTP clients for remote agents |
| `app/agents/provenance.py` | Execution traces |
| `app/agent_services/*.py` | Independent Plot / Character / Critic FastAPI services |

---

## 4. How to exercise this slice

```powershell
$env:STORY_AGENT_PROVIDER = "mock"
python scripts/test_multi_agent_workflow.py
pytest tests/test_story_graph.py tests/test_agent_services.py tests/test_provenance.py tests/test_mock_story_agents.py -v
```

Remote service example:

```powershell
python -m uvicorn app.agent_services.plot:app --port 8001
```

On GCP, the manifests run these services as separate Deployments; Cloud NAT and Secret Manager supply Gemini access.

---

## 5. Interfaces with the other perspectives

| Direction | Interface |
|---|---|
| Architecture / platform | Agent roles, VPCC stage design, local/remote split |
| Deployment & measurement | Container entry points, health endpoints, env vars, mock CPU load for HPA |
| Commit boundary | `run_story_workflow(...)` returns proposals, status and traces |

---

## 6. Limitations

- Critic approval is not a guarantee of narrative quality; a scoring rubric is still required.
- Agents run sequentially; no parallel negotiation.
- LLM latency, cost and rate limits are external.
- Mock output must never be used as narrative-quality evidence.
- Coordination-overhead experiments belong with the cloud evidence stream.

---

## 7. Technologies

Python 3.12, LangGraph, LangChain Google GenAI, Gemini, Pydantic, FastAPI, HTTPX, Pytest.

---

**Author of this perspective:** Mohammed Alfaz Khadar — multi-agent AI and LangGraph orchestration.  
**Module:** CO4219 / CO7219 — Internet and Cloud Computing.
