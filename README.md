# Consistency-Aware Distributed Multi-Agent Storytelling Cloud

### A Private Kubernetes Cloud for Autonomous Multi-Agent Collaboration, Narrative Consistency and Distributed State Management

<p align="center">
  <strong>Research & Engineering Project</strong><br/>
  CO4219 / CO7219 — Internet and Cloud Computing
</p>

<p align="center">
  Python 3.12 · FastAPI · LangGraph · Gemini · PostgreSQL · K3s · GKE · Cloud SQL · Kubernetes · Multipass · Buildah
</p>

---

## 1. Project Overview

The **Consistency-Aware Distributed Multi-Agent Storytelling Cloud** is a research-oriented distributed application that investigates how autonomous AI agents can collaboratively generate, evaluate and revise a shared narrative while operating within a private cloud infrastructure.

The system decomposes storytelling into specialised autonomous responsibilities rather than relying on a single language-model interaction. Multiple agents independently analyse narrative context, propose developments, evaluate contributions and revise content according to structured feedback.

A coordination layer manages agent execution, while PostgreSQL maintains an authoritative, version-controlled representation of the shared story.

The first private-cloud iteration uses two Ubuntu virtual machines provisioned through Multipass and connected through a lightweight Kubernetes cluster powered by K3s. A second deployment target runs the same application on a regional private-node GKE cluster with Cloud SQL for PostgreSQL.

The project combines five key engineering domains:

- **Distributed systems:** Multi-node deployment, inter-service communication and workload coordination.
- **Multi-agent artificial intelligence:** Role-specialised autonomous agents collaborating on narrative generation.
- **Application orchestration:** LangGraph-based workflow management and conditional agent transitions.
- **Data consistency:** Transactional updates, version validation and conflict detection.
- **Cloud infrastructure:** Private virtualised infrastructure, containerisation, Kubernetes scheduling and persistent storage.

The central research objective is to understand the trade-offs between autonomous agent coordination, shared-state consistency, narrative coherence and distributed-system performance.

## 2. Problem Statement

Collaborative AI storytelling introduces a coordination problem when multiple autonomous agents independently analyse and modify the same narrative.

Each agent may operate using a different interpretation of the existing story. Concurrent proposals can introduce contradictory events, inconsistent character motivations, duplicated developments or revisions based on outdated information.

These challenges become more significant when agents execute independently across containers or virtual machines and communicate over a distributed network.

A shared database alone does not guarantee narrative consistency. Concurrent writers may overwrite one another, stale proposals may be accepted, and users may observe different versions of the same story.

Consequently, a distributed storytelling application requires mechanisms that coordinate agent reasoning, validate proposed changes, preserve a canonical shared state and manage concurrent updates.

**Core problem statement:**

How can a distributed multi-agent application coordinate autonomous narrative generation and concurrent modifications while preserving an authoritative, coherent shared story state, and what consistency, availability and performance trade-offs arise from the coordination mechanisms?

### 2.1 Challenges addressed

| Challenge | Engineering response |
|---|---|
| Conflicting agent contributions | Role-based agent coordination and critic evaluation |
| Narrative contradictions | Structured coherence and continuity assessment |
| Concurrent story updates | Version-based optimistic concurrency control |
| Stale agent proposals | Conditional transactional commits |
| Shared-state management | PostgreSQL canonical story representation |
| Unbounded agent revisions | Bounded revision policy |
| Distributed workload execution | Kubernetes-based deployment architecture |
| Resource constraints | Kubernetes requests, limits and resource quotas |
| Unobservable execution | Health probes, provenance traces, Cloud Monitoring / Logging |

## 3. Research Question, Hypothesis and Objectives

### 3.1 Primary research question

How do agent coordination and shared-state consistency mechanisms affect narrative coherence, throughput, latency, scalability and fault tolerance in a distributed multi-agent storytelling system?

### 3.2 Research hypothesis

Explicit agent coordination combined with version-controlled transactional shared-state updates should reduce conflicting narrative modifications and improve the consistency of accepted story revisions.

However, proposal validation, critique, coordination, retries and transactional commits may introduce additional processing overhead, potentially affecting throughput and response latency.

The hypothesis will be evaluated through controlled experiments rather than assuming that stronger consistency always provides the best overall system performance.

### 3.3 Research objectives

1. Design a private cloud architecture for distributed multi-agent storytelling.
2. Implement independently deployable and role-specialised agent services.
3. Develop an explicit application-level coordination workflow.
4. Maintain an authoritative and persistent shared narrative state.
5. Implement transactional updates and version-based conflict detection.
6. Support multiple users and concurrent revision requests.
7. Investigate horizontal scaling and resource-aware workload management.
8. Evaluate narrative coherence, consistency, latency, throughput and fault recovery.
9. Analyse CAP-related trade-offs, architectural limitations and operational costs.

## 4. System Architecture

The architecture separates cloud infrastructure, application access, agent reasoning, workflow orchestration, consistency management and persistent data storage.

Two distinct orchestration mechanisms are used:

- **Kubernetes/K3s:** Infrastructure-level orchestration of container workloads.
- **LangGraph:** Application-level orchestration of autonomous agent execution.

These mechanisms have different responsibilities and are not interchangeable.

### 4.1 High-level logical architecture

```mermaid
flowchart TB
    U["Multiple Users / Story Clients"]

    subgraph ACCESS["APPLICATION ACCESS LAYER"]
        API["FastAPI Gateway"]
        VALID["Pydantic Validation"]
    end

    subgraph ORCHESTRATION["APPLICATION ORCHESTRATION LAYER"]
        LG["LangGraph Coordinator"]
        STATE["Workflow State<br/>Story Context · Version · Feedback"]
        ROUTER{"Conditional Workflow Router"}
    end

    subgraph AGENTS["AUTONOMOUS AGENT LAYER"]
        P["Plot Agent<br/>Conflict · Events · Causality"]
        C["Character Agent<br/>Motivation · Dialogue"]
        R["Critic Agent<br/>Coherence · Continuity"]
    end

    subgraph CONSISTENCY["CONSISTENCY MANAGEMENT"]
        VC["Version Validation"]
        TX["Transactional Commit"]
        CF["Conflict Detection"]
    end

    subgraph DATA["PERSISTENT DATA LAYER"]
        DB[("PostgreSQL<br/>Canonical Story State")]
        EV[("Story Event History<br/>JSONB Provenance")]
    end

    U --> API
    API --> VALID
    VALID --> LG
    LG <--> STATE

    LG --> P
    P --> C
    C --> R
    R --> ROUTER

    ROUTER -->|"Revision required"| C
    ROUTER -->|"Approved"| VC
    ROUTER -->|"Rejected"| API

    VC --> CF
    CF -->|"Stale version"| API
    CF -->|"Valid version"| TX

    TX --> DB
    TX --> EV

    DB -->|"Latest committed state"| API
    API --> U

    classDef access fill:#1e3a8a,color:#fff,stroke:#60a5fa
    classDef orchestration fill:#4c1d95,color:#fff,stroke:#a78bfa
    classDef agents fill:#064e3b,color:#fff,stroke:#34d399
    classDef consistency fill:#78350f,color:#fff,stroke:#fbbf24
    classDef storage fill:#164e63,color:#fff,stroke:#22d3ee

    class API,VALID access
    class LG,STATE,ROUTER orchestration
    class P,C,R agents
    class VC,TX,CF consistency
    class DB,EV storage
```

This is the logical application architecture. It does not imply that every component is already independently deployed as a container.

## 5. Private Cloud Infrastructure Architecture

### 5.1 Physical and virtual infrastructure

The private cloud is hosted on a Windows development machine using Hyper-V virtualisation and Multipass for Ubuntu virtual-machine management.

The two-node K3s environment provides the infrastructure foundation for distributed container workloads.

```mermaid
flowchart TB
    HOST["PHYSICAL HOST<br/>Windows 10 Pro"]

    subgraph VIRTUALISATION["VIRTUALISATION LAYER"]
        MP["Multipass"]
        HV["Hyper-V"]
        NET["Private VM Networking"]
    end

    subgraph PRIVATECLOUD["PRIVATE CLOUD — K3s CLUSTER"]

        subgraph NODE1["NODE 1 — story-cloud-01"]
            OS1["Ubuntu 24.04 LTS"]
            K1["K3s Server / Control Plane"]
            CR1["containerd Runtime"]
            API1["FastAPI Workload"]
            DB1[("PostgreSQL 16")]
            PV1["Persistent Volume<br/>local-path"]
        end

        subgraph NODE2["NODE 2 — story-cloud-02"]
            OS2["Ubuntu 24.04 LTS"]
            K2["K3s Agent / Worker"]
            CR2["containerd Runtime"]
            W2["Distributed Workload Placement"]
        end
    end

    HOST --> MP
    MP --> HV
    HV --> NET
    NET --> NODE1
    NET --> NODE2

    K1 --> CR1
    K2 --> CR2

    CR1 --> API1
    API1 --> DB1
    DB1 --> PV1

    K1 <-->|"Cluster communication"| K2
    CR2 --> W2
    W2 <-->|"Cluster networking"| API1

    classDef infra fill:#172554,color:#fff,stroke:#60a5fa
    classDef app fill:#064e3b,color:#fff,stroke:#34d399
    classDef storage fill:#713f12,color:#fff,stroke:#fbbf24

    class MP,HV,NET,K1,K2,CR1,CR2,OS1,OS2 infra
    class API1,W2 app
    class DB1,PV1 storage
```

### 5.2 Infrastructure configuration

| Component | Configuration / responsibility |
|---|---|
| Physical host | Windows 10 Pro |
| Virtualisation | Hyper-V |
| VM management | Multipass 1.17 |
| Operating system | Ubuntu 24.04 LTS |
| Node 1 | `story-cloud-01` |
| Node 2 | `story-cloud-02` |
| Kubernetes distribution | K3s |
| Container runtime | containerd |
| Image builder | Buildah |
| Database | PostgreSQL 16 |
| Storage provisioner | K3s local-path |
| Database storage | 5 GiB PVC, ReadWriteOnce |
| Application namespace | `storytelling` |

The current environment is a two-node research cluster, not a production high-availability Kubernetes or database deployment.

### 5.3 Infrastructure responsibilities

**Multipass and Hyper-V**

Provide virtual-machine provisioning, isolation and lifecycle management.

**K3s**

Manages Kubernetes resources, scheduling and deployment across the registered nodes.

**containerd**

Executes container images within the Kubernetes nodes.

**Buildah**

Builds OCI-compatible application images independently of the Kubernetes runtime.

**PostgreSQL**

Provides persistent storage for the canonical story and revision history.

## 6. Distributed Multi-Agent Architecture

The application uses three specialised agent roles coordinated by LangGraph.

Each agent has a distinct reasoning responsibility and returns structured output validated through Pydantic schemas.

### 6.1 Plot Agent

The Plot Agent analyses the existing narrative and user requirements.

Its responsibilities include:

- Identifying the central narrative conflict.
- Proposing causally connected story events.
- Evaluating unresolved narrative questions.
- Maintaining alignment with existing story context.

**Output:** Structured plot proposal.

### 6.2 Character Agent

The Character Agent develops the narrative using the plot proposal and critic feedback.

Its responsibilities include:

- Character development.
- Character motivations.
- Dialogue generation.
- Narrative continuation.
- Addressing identified continuity issues.

**Output:** Structured character and continuation proposal.

### 6.3 Critic Agent

The Critic Agent independently evaluates the proposed narrative changes.

Its responsibilities include:

- Narrative coherence assessment.
- Character continuity validation.
- Causal consistency analysis.
- Identification of contradictions.
- Revision recommendations.
- Approval or rejection of the proposal.

**Output:** Structured critic evaluation containing approval status, coherence score, continuity issues, causal issues and revision instructions.

### 6.4 Agent interaction architecture

```mermaid
flowchart TB
    INPUT["User Story Request"]
    COORD["LangGraph Coordinator"]

    subgraph AGENTS["ROLE-SPECIALISED AGENTS"]
        P["PLOT AGENT<br/>Conflict and Events"]
        C["CHARACTER AGENT<br/>Motivation and Dialogue"]
        R["CRITIC AGENT<br/>Coherence and Continuity"]
    end

    DECISION{"Critic Decision"}

    INPUT --> COORD
    COORD --> P
    P --> C
    C --> R
    R --> DECISION

    DECISION -->|"Revision feedback"| C
    DECISION -->|"Approved"| COORD
    DECISION -->|"Rejected"| COORD

    COORD --> OUTPUT["Workflow Result"]

    classDef agent fill:#064e3b,color:#fff,stroke:#34d399
    classDef coordinator fill:#4c1d95,color:#fff,stroke:#a78bfa

    class P,C,R agent
    class COORD coordinator
```

Agents can run in two modes controlled by `AGENT_EXECUTION_MODE`:

- **`local`:** plot, character and critic execute inside the API process (default for local development).
- **`remote`:** the LangGraph coordinator calls independently deployed agent HTTP services (`app/agent_services/` + `app/agents/remote_agents.py`).

On GKE, agents run as separate Deployments with HPA, NetworkPolicy isolation, retries and per-agent circuit breakers.

## 7. Application Orchestration Using LangGraph

LangGraph represents the multi-agent application as a stateful directed workflow.

The workflow controls the execution sequence, preserves intermediate proposals, manages feedback and applies bounded revision policies.

### 7.1 Workflow state

The current workflow state includes:

- Story title.
- Current story content.
- User request.
- Plot proposal.
- Character proposal.
- Critic evaluation.
- Revision feedback.
- Revision attempt counter.
- Critic evaluation counter.
- Workflow status.

### 7.2 Workflow transitions

```mermaid
flowchart TD
    START(["Start Revision"])
    READ["Read Current Story Context"]
    PLOT["Plot Agent"]
    CHARACTER["Character Agent"]
    CRITIC["Critic Agent"]
    APPROVED{"Approved?"}
    LIMIT{"Revision Limit Reached?"}
    FEEDBACK["Prepare Revision Feedback"]
    REVISE["Revise Proposal"]
    REJECT["Return Rejected Proposal"]
    COMMIT["Send Approved Proposal to Commit Layer"]
    END(["Workflow Complete"])

    START --> READ
    READ --> PLOT
    PLOT --> CHARACTER
    CHARACTER --> CRITIC
    CRITIC --> APPROVED

    APPROVED -->|"Yes"| COMMIT
    APPROVED -->|"No"| LIMIT

    LIMIT -->|"No"| FEEDBACK
    FEEDBACK --> REVISE
    REVISE --> CRITIC

    LIMIT -->|"Yes"| REJECT
    REJECT --> END
    COMMIT --> END
```

The current workflow has a maximum of two revision attempts. It terminates with an approved or rejected result rather than executing unlimited revision cycles.

### 7.3 Orchestration versus infrastructure scheduling

| Responsibility | Mechanism |
|---|---|
| Agent reasoning | Gemini model integration |
| Agent workflow transitions | LangGraph |
| Structured state validation | Pydantic |
| Application API | FastAPI |
| Container scheduling | Kubernetes |
| Cluster workload management | K3s / GKE |
| Container execution | containerd |
| Shared persistent state | PostgreSQL / Cloud SQL |

## 8. Shared-State Consistency Architecture

A central challenge is ensuring that accepted agent contributions are based on a valid version of the canonical story.

### 8.1 Authoritative shared story

PostgreSQL acts as the authoritative writer for story state.

The current data model contains two principal entities.

**Story**

- UUID identifier.
- Story title.
- Current narrative content.
- Version number.
- Creation timestamp.
- Updated timestamp.

**StoryEvent**

- Event identifier.
- Story identifier.
- Committed version.
- Agent identifier.
- Event type.
- Structured JSONB payload.
- Creation timestamp.

This separates the current canonical story from its revision and event history.

### 8.2 Optimistic concurrency control

The application implements version-based conflict detection through a conditional SQL update.

```sql
UPDATE stories
SET
    content = :new_content,
    version = version + 1
WHERE
    id = :story_id
    AND version = :expected_version
RETURNING version;
```

The update succeeds only when the current database version equals the proposal's expected version.

If another request has already committed a newer version, the conditional update returns no matching row and the application rejects the stale proposal.

The story update and corresponding StoryEvent are written in the same transaction.

### 8.3 Versioned Proposal–Critique–Commit (VPCC)

The project uses the name **Versioned Proposal–Critique–Commit (VPCC)** to describe its application-specific coordination workflow.

VPCC is a project-defined design, not a claim of a new formal consensus algorithm.

Its stages are:

1. **Read:** retrieve the canonical story and version.
2. **Propose:** agents generate candidate developments.
3. **Critique:** the critic evaluates continuity and coherence.
4. **Revise:** feedback is returned to the relevant agent.
5. **Validate:** verify that the proposal is based on the latest version.
6. **Commit:** perform a conditional transactional update.
7. **Verify:** expose the latest committed story to subsequent readers.

### 8.4 Consistency protocol sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant API as FastAPI
    participant DB as PostgreSQL
    participant LG as LangGraph
    participant P as Plot Agent
    participant C as Character Agent
    participant R as Critic Agent

    User->>API: Submit revision request
    API->>DB: Read story and version v
    DB-->>API: Canonical story, version v

    API->>LG: Start workflow with snapshot v

    LG->>P: Analyse narrative
    P-->>LG: Plot proposal

    LG->>C: Develop characters and dialogue
    C-->>LG: Character proposal

    LG->>R: Evaluate narrative
    R-->>LG: Critic evaluation

    alt Revision required
        LG->>C: Send revision feedback
        C-->>LG: Revised proposal
        LG->>R: Re-evaluate
        R-->>LG: Updated evaluation
    end

    alt Approved proposal
        LG->>DB: Conditional update WHERE version = v

        alt Version matches
            DB->>DB: Increment version
            DB->>DB: Append event in same transaction
            DB-->>LG: Commit successful
            LG-->>API: Committed revision
            API-->>User: Return updated story
        else Stale proposal
            DB-->>LG: Version conflict
            LG-->>API: Conflict response
            API-->>User: HTTP 409
        end

    else Rejected proposal
        LG-->>API: Rejected result
        API-->>User: Return critic evaluation
    end
```

### 8.5 Transaction boundaries

The language-model execution is performed outside the final database transaction.

This avoids holding database locks while waiting for potentially slow external model responses.

The final database transaction is used only for:

- Validating the expected story version.
- Updating the canonical story.
- Incrementing the version.
- Appending the corresponding event record.

This design reduces the duration of database transactions while retaining conditional commit semantics.

## 9. CAP Theorem and Distributed-System Trade-offs

The CAP theorem describes the consistency and availability trade-offs that arise when a distributed system experiences a network partition.

The project favours consistency for authoritative story updates.

If a proposal cannot be validated against the canonical state, the application rejects or defers the authoritative write rather than allowing divergent versions to be committed.

This design prioritises:

- An authoritative shared story.
- Version-validated writes.
- Detection of stale updates.
- Atomic story and event persistence.

However, the approach introduces availability limitations.

| Scenario | Expected behaviour |
|---|---|
| Normal operation | Valid proposals can be committed |
| Concurrent updates | Stale proposals are rejected |
| Database unavailable | Authoritative writes cannot complete |
| Database network partition | Commit validation may fail |
| Agent failure | Workflow execution may fail or require retry |
| Worker node failure | Workloads on that node may become unavailable |

The default deployment uses one PostgreSQL instance (K3s PVC or zonal Cloud SQL) and does not enable database high availability unless `DB_AVAILABILITY=REGIONAL` is configured on GCP.

Optimistic concurrency control is not distributed consensus. The system does not claim to maintain authoritative write availability during database isolation.

## 10. Technology Stack

### 10.1 Programming languages

| Language | Usage |
|---|---|
| Python 3.12 | Application, agents, API and tests |
| SQL | Relational data model and transactional operations |
| YAML | Kubernetes manifests and configuration |
| PowerShell | Windows infrastructure administration |
| Markdown | Research and technical documentation |

### 10.2 AI and application technologies

| Technology | Purpose |
|---|---|
| Python | Application runtime |
| FastAPI | REST API framework |
| LangGraph | Multi-agent workflow orchestration |
| LangChain Google GenAI | Gemini integration |
| Gemini 2.5 Flash | Default language model (`GEMINI_MODEL`) |
| Pydantic | Structured validation and schemas |
| SQLAlchemy | ORM and database transactions |
| Psycopg | PostgreSQL driver |
| Alembic | Database migration tooling |
| Uvicorn | ASGI server |
| Pytest | Automated testing |
| HTTPX | HTTP client and testing |

### 10.3 Cloud and infrastructure technologies

| Technology | Purpose |
|---|---|
| Windows 10/11 Pro | Physical development host |
| Hyper-V | Virtualisation |
| Multipass | Virtual-machine provisioning (K3s iteration) |
| Ubuntu 24.04 LTS | Cloud-node operating system |
| K3s | Lightweight Kubernetes distribution (first private cloud) |
| GKE | Regional private-node Kubernetes cluster (GCP iteration) |
| Cloud SQL | Managed PostgreSQL 16 with private IP |
| Artifact Registry | Container image registry |
| Cloud Build | Remote OCI image builds |
| Cloud NAT / VPC | Private networking and egress for Gemini API |
| Kubernetes | Container workload orchestration |
| containerd | Container runtime |
| Buildah | OCI image construction on Multipass/K3s |
| PostgreSQL 16 | Persistent shared-state database |
| HorizontalPodAutoscaler | Per-service replica autoscaling on GKE |
| NetworkPolicy | API-only access to agent services |
| Kubernetes PVC | Persistent volume allocation (K3s) |
| ResourceQuota | Namespace resource constraints |
| LimitRange | Default and maximum resource policies |
| Git | Source control |
| GitHub | Repository hosting and version history |

## 11. Repository Structure

```text
Distributed-multi-agent-storytelling-cloud/
│
├── app/
│   ├── agents/
│   │   ├── graph.py                 # LangGraph workflow (local/remote)
│   │   ├── model.py                 # Gemini adapter
│   │   ├── mock_story_agents.py     # Deterministic mock agents
│   │   ├── provenance.py            # Execution traces
│   │   ├── remote_agents.py         # HTTP clients for remote agents
│   │   ├── resilience.py            # Retries + circuit breakers
│   │   ├── schemas.py
│   │   └── story_agents.py          # Provider switch (gemini|mock)
│   │
│   ├── agent_services/              # Standalone agent FastAPI apps
│   │   ├── plot.py
│   │   ├── character.py
│   │   ├── critic.py
│   │   └── common.py
│   │
│   ├── api/
│   │   ├── main.py                  # API + health + static studio
│   │   └── routes/
│   │       └── stories.py           # CRUD, revisions, SSE stream
│   │
│   ├── core/
│   │   └── config.py
│   │
│   ├── db/
│   │   ├── models.py
│   │   └── session.py
│   │
│   ├── schemas/
│   │   └── story.py
│   │
│   ├── services/
│   │   ├── agent_workflow_service.py  # VPCC + conflict rebase
│   │   └── story_service.py           # Version-checked commits
│   │
│   └── static/                      # Storytelling Studio UI
│       ├── index.html
│       ├── app.js
│       └── styles.css
│
├── docs/
│   ├── gcp-deployment.md
│   └── team/                        # Per-contributor perspective docs
│
├── k8s/
│   ├── storytelling-api.yaml        # K3s / Multipass iteration
│   └── gke/                         # GKE manifests + migration Job
│
├── migrations/
│   └── Alembic migration scripts
│
├── scripts/
│   ├── gcp/                         # provision / build / deploy / teardown
│   ├── load_test.py                 # Conflict + throughput experiments
│   ├── verify_postgres.py
│   ├── verify_story_events.py
│   └── test_*.py                    # Manual verification helpers
│
├── tests/                           # Pytest regression suite
│
├── .env.example
├── alembic.ini
├── character-agent.yaml             # K3s agent Deployments
├── plot-agent.yaml
├── critic-agent.yaml
├── cloudbuild.yaml
├── Containerfile
├── pytest.ini
├── requirements.in
├── requirements.lock
├── VERSION
└── README.md
```

`experiments/` is created when you run `scripts/load_test.py` with an `--output` path; it is not committed by default.

## 12. Local Development and Execution

### 12.1 Prerequisites

- Python 3.12.
- Git.
- Access to a PostgreSQL instance.
- Gemini API credentials for the configured model integration.
- Windows, Linux or macOS development environment.

### 12.2 Clone the repository

```bash
git clone https://github.com/VIGNESH-MT/Distributed-multi-agent-storytelling-cloud.git

cd Distributed-multi-agent-storytelling-cloud
```

### 12.3 Create a virtual environment

Windows PowerShell:

```powershell
py -3.12 -m venv .venv

.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3.12 -m venv .venv

source .venv/bin/activate
```

### 12.4 Install dependencies

```bash
python -m pip install --upgrade pip

pip install --require-hashes -r requirements.lock
```

### 12.5 Configure environment variables

Windows:

```powershell
Copy-Item .env.example .env
```

Linux/macOS:

```bash
cp .env.example .env
```

Configure the local PostgreSQL connection and model credentials. Start from `.env.example`:

```dotenv
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=15432
POSTGRES_DB=storytelling
POSTGRES_USER=storyapp
POSTGRES_PASSWORD=replace_with_your_local_secret

# gemini | mock
STORY_AGENT_PROVIDER=gemini
GEMINI_API_KEY=replace_with_your_api_key
GEMINI_MODEL=gemini-2.5-flash

# local: agents inside the API process; remote: HTTP agent services
AGENT_EXECUTION_MODE=local
PLOT_AGENT_URL=http://storytelling-plot-agent:8000
CHARACTER_AGENT_URL=http://storytelling-character-agent:8000
CRITIC_AGENT_URL=http://storytelling-critic-agent:8000

AGENT_REQUEST_TIMEOUT_SECONDS=240
AGENT_RETRY_ATTEMPTS=2
AGENT_CIRCUIT_FAILURE_THRESHOLD=3
AGENT_CIRCUIT_RESET_SECONDS=30
AGENTIC_CONFLICT_REBASE_ATTEMPTS=1
MOCK_AGENT_CPU_MS=0
```

Never commit `.env` or publish API credentials.

### 12.6 Apply database migrations

With PostgreSQL reachable on the configured host/port:

```bash
alembic upgrade head
```

### 12.7 Run the local application

```bash
python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --reload
```

For infrastructure/scaling checks without Gemini cost:

```powershell
$env:STORY_AGENT_PROVIDER = "mock"
python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Open:

| URL | Purpose |
|---|---|
| http://127.0.0.1:8000/ | Storytelling Studio UI |
| http://127.0.0.1:8000/docs | Interactive Swagger API |
| http://127.0.0.1:8000/health | Application health and version |
| http://127.0.0.1:8000/health/live | Liveness check |
| http://127.0.0.1:8000/health/ready | Readiness check (requires DB) |

### 12.8 Application endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Application health |
| `/health/live` | GET | Liveness |
| `/health/ready` | GET | Readiness |
| `/stories` | POST | Create a story |
| `/stories/{story_id}` | GET | Retrieve a story |
| `/stories/{story_id}/stream` | GET | SSE feed of committed story updates |
| `/stories/{story_id}/revisions` | POST | Submit a version-controlled revision |
| `/stories/{story_id}/agentic-revisions` | POST | Execute an agentic revision workflow |

Standalone agent services expose `/health` and `/invoke` when run from `app.agent_services.*`. The interactive Swagger documentation provides request and response schemas.

## 13. Containerisation and Kubernetes Deployment

The application is packaged using Buildah and executed by the K3s containerd runtime.

The Containerfile uses:

- Python 3.12 slim base image.
- Hash-locked dependency installation.
- Dedicated non-root application user.
- Minimal runtime dependencies.
- Uvicorn application startup.

Buildah and containerd maintain separate image stores. Consequently, a locally built image must be explicitly imported into containerd or distributed through an image registry before Kubernetes can deploy it.

### 13.1 Kubernetes design

The application deployment is designed around:

- Explicit CPU and memory requests.
- CPU and memory limits.
- Health and readiness probes.
- Non-root execution.
- Read-only root filesystem.
- Kubernetes Secrets for credentials.
- Persistent volumes for database data.
- Separate application and infrastructure orchestration.

### 13.2 Resource governance

The storytelling namespace uses Kubernetes ResourceQuota and LimitRange policies to constrain workload resource consumption.

This provides a controlled environment for evaluating how agent workloads behave under limited CPU and memory availability.

### 13.3 Deployment topology

**K3s / Multipass:** manifests in `k8s/storytelling-api.yaml` and the root `*-agent.yaml` files place the API and agent workloads on the two-node research cluster.

**GKE:** manifests in `k8s/gke/` deploy the API coordinator and three independent agent services with HPA (2–4 replicas), zone/node topology spread, NetworkPolicy, a migration Job and a global HTTP load balancer.

### 13.4 Google Cloud (GKE) deployment

A second deployment target runs the same image on a regional, private-node GKE cluster inside a dedicated VPC, with Cloud SQL for PostgreSQL (private IP), Artifact Registry, a global load balancer, per-service HorizontalPodAutoscalers and Cloud Monitoring.

- Manifests: `k8s/gke/`
- Provisioning, build, deploy and teardown scripts: `scripts/gcp/`
- Concurrency and throughput experiments: `scripts/load_test.py`
- Step-by-step guide: [`docs/gcp-deployment.md`](docs/gcp-deployment.md)

### 13.5 Step-by-step: from zero to a working GCP deployment

Work through these steps in order. Each one ends with a check; only continue when it passes.

#### Terminology: project, VMs and managed services

| Term | What it is |
|---|---|
| **GCP project** | A container for resources, billing and permissions. It is not a machine. |
| **GKE nodes** | The virtual machines (Compute Engine instances) that run the containers. You get one per zone (3 in total). |
| **Pods** | Containers scheduled onto the nodes (API and agents). |
| **Cloud SQL** | A managed PostgreSQL service. Google runs the database server, so there is no VM to administer. |
| **Artifact Registry** | Stores the container image that every node pulls. |

#### Step 0: Push the code (your Windows machine)

```powershell
cd c:\Users\kanis\projects_beta\Distributed-multi-agent-storytelling-cloud
git add -A
git commit -m "Add GKE deployment"
git push -u origin dev-phase-gcp-1
```

Check: the branch appears on GitHub.

#### Step 1: Prepare the Google Cloud project (browser, once)

1. Sign in at <https://console.cloud.google.com>.
2. Create a project from the project picker and note its **Project ID** (not the name).
3. Link a billing account under **Billing**. Free-trial credit works.
4. Create a budget under **Billing > Budgets & alerts** (for example 50 USD, with alerts at 50, 90 and 100%).
5. Create a Gemini API key at <https://aistudio.google.com/apikey>.

Check: the project shows billing as **Enabled**.

#### Step 2: Open Cloud Shell and configure

1. Click the `>_` icon (top right) in the console to open Cloud Shell.
2. Run:

   ```bash
   gcloud config set project YOUR_PROJECT_ID
   git clone https://github.com/VIGNESH-MT/Distributed-multi-agent-storytelling-cloud.git
   cd Distributed-multi-agent-storytelling-cloud
   git checkout dev-phase-gcp-1
   cp scripts/gcp/config.env.example scripts/gcp/config.env
   nano scripts/gcp/config.env
   chmod +x scripts/gcp/*.sh
   ```

3. In `config.env`, set `PROJECT_ID=YOUR_PROJECT_ID` and `AGENT_PROVIDER=mock` for the first run. Mock agents test the infrastructure without Gemini costs.

Check: `ls scripts/gcp` lists the scripts.

#### Step 3: Provision the infrastructure (about 25 minutes)

```bash
./scripts/gcp/01-provision.sh
```

The script creates the network, Cloud NAT, the database, the registry, the static IP and the GKE cluster. It is safe to re-run.

Check: `kubectl get nodes -L topology.kubernetes.io/zone` shows 3 `Ready` nodes in 3 different zones.

If it fails partway, fix the error and run the same command again.
- Quota or CPU limit: set `MAX_NODES=3` in `config.env`.
- `master-ipv4-cidr` error: add `--master-ipv4-cidr 172.16.0.32/28` to the cluster create command in `01-provision.sh`.

#### Step 4: Build the image (about 5 minutes)

```bash
./scripts/gcp/02-build.sh
```

Check: the output ends with `Image pushed`. If Cloud Build reports a permission error, set `BUILD_WITH=docker` in `config.env` and run the script again.

#### Step 5: Deploy

```bash
./scripts/gcp/03-deploy.sh
```

The script runs the database migration, starts the API and the three agents, and creates the load balancer.

Check:
- The migration log shows the Alembic upgrade with no errors.
- `kubectl -n storytelling get pods -o wide` shows 2 `Running` pods per service, spread across nodes.
- `kubectl -n storytelling get hpa` lists 4 autoscalers.

#### Step 6: Verify the application end to end

Wait 5 to 10 minutes after the first deploy; the load balancer returns 404 or 502 until it is ready.

```bash
STATIC_IP=$(gcloud compute addresses describe storytelling-ip --global --format='value(address)')
curl http://$STATIC_IP/health
curl http://$STATIC_IP/health/ready
```

Expected: `healthy`, then `ready`. The `ready` response confirms the API can reach Cloud SQL.

Run a full multi-agent revision:

```bash
curl -s -X POST http://$STATIC_IP/stories -H 'Content-Type: application/json' \
  -d '{"title":"Test","initial_content":"Mira notices a signal from an abandoned island."}'
# copy the "id" from the response, then:
curl -s -X POST http://$STATIC_IP/stories/STORY_ID/agentic-revisions -H 'Content-Type: application/json' \
  -d '{"expected_version":1,"user_request":"Continue the story with a meaningful discovery."}'
```

Check: `"status":"committed"`, `committed_version` is 2, and every entry in `provenance.agent_traces` has `"execution_location":"remote"`. Also open `http://STATIC_IP/` in a browser.

If the revision returns 502, read the agent logs: `kubectl -n storytelling logs deploy/storytelling-plot-agent`.

#### Step 7: Switch to real Gemini agents

```bash
printf '%s' "YOUR_GEMINI_KEY" | gcloud secrets create gemini-api-key --data-file=-
nano scripts/gcp/config.env      # set AGENT_PROVIDER=gemini
./scripts/gcp/03-deploy.sh
```

Check: the Step 6 revision now shows `"provider":"gemini"` and a model name in the traces.

#### Step 8: Collect evidence for the report and video

1. **Consistency under concurrent users:**

   ```bash
   pip install --user httpx
   python3 scripts/load_test.py --base-url http://$STATIC_IP conflict --clients 5 --output experiments/conflict-5.json
   ```

   Expected: exactly one `committed`, the rest `conflict`, and `"consistent": true`.

2. **Dynamic scaling:** set `AGENT_PROVIDER=mock` and `MOCK_AGENT_CPU_MS=300`, then run `./scripts/gcp/03-deploy.sh`. In one tab, watch `kubectl -n storytelling get hpa -w`. In another, run:

   ```bash
   python3 scripts/load_test.py --base-url http://$STATIC_IP throughput --clients 20 --duration 300 --output experiments/throughput-20.json
   ```

   Agent replicas should grow from 2 towards 4. Report these results as synthetic, because they use mock agents.

3. **Fault tolerance:** delete a critic pod and confirm requests still succeed:

   ```bash
   kubectl -n storytelling delete pod -l app.kubernetes.io/name=storytelling-critic-agent
   ```

   Section 8.4 of [`docs/gcp-deployment.md`](docs/gcp-deployment.md) also covers draining a node.

4. **Monitoring:** capture the workload charts in the console (Kubernetes Engine > Workloads) and Cloud Monitoring.

Take screenshots as you go; the report needs them.

#### Step 9: Tear down to stop charges

```bash
./scripts/gcp/99-teardown.sh
```

Download your `experiments/*.json` files first. Teardown deletes the database and all stories.

#### Known limits

- Free-trial GCP accounts are limited to 8 vCPUs; keep `MAX_NODES` at 3–4 for `e2-standard-2`.
- First load-balancer provisioning can take 5–10 minutes (`404`/`502` until ready).
- `tests/test_story_service.py` and the live readiness path need a running PostgreSQL instance (local port `15432` or Cloud SQL).

## 14. Testing and Verification

The project uses application-level automated tests and infrastructure-level verification.

### 14.1 Application tests

Current regression tests cover:

- API health, liveness, readiness and OpenAPI availability.
- Database-unavailable readiness and write handling (`503`).
- Story service commits and stale-version rejection.
- Mock agent behaviour and revision feedback.
- LangGraph approval, rejection, revision limits and feedback propagation.
- Local and remote provenance / agent execution traces.
- Remote agent HTTP endpoints (`app/agent_services`).
- Retries and circuit-breaker behaviour.
- Commit-time conflict rebase (`AGENTIC_CONFLICT_REBASE_ATTEMPTS`).

Run (mock agents; no Gemini key required for most unit tests):

```powershell
$env:POSTGRES_PASSWORD = "test"
$env:STORY_AGENT_PROVIDER = "mock"
pytest tests -v
```

`tests/test_story_service.py` and the live readiness path need a reachable PostgreSQL instance (local port `15432` or Cloud SQL).

### 14.2 Infrastructure tests

Infrastructure verification includes:

- Multipass VM status.
- K3s node readiness.
- Kubernetes deployment status.
- PostgreSQL health.
- Persistent volume binding.
- Database authentication.
- Persistence across PostgreSQL pod replacement.
- Container image build and import.

A database persistence probe has survived PostgreSQL pod replacement using the same persistent volume.

This verifies persistence across pod replacement on the same node and volume. It does not establish recovery from node failure, disk failure or database-instance failure.

## 15. Experimental Methodology

The project will evaluate the effects of agent coordination and consistency mechanisms using controlled, repeatable workloads.

### 15.1 Experimental conditions

| Condition | Coordination mechanism |
|---|---|
| Baseline | Independent updates with a last-write-wins comparison |
| Experiment A | Proposal and critic workflow |
| Experiment B | Proposal, critic and version-checked transactional commit |

The comparison is intended to identify the effect of coordination and conflict detection on narrative quality and system performance.

### 15.2 Performance metrics

| Metric | Measurement objective |
|---|---|
| Throughput | Successfully committed revisions per unit time |
| p50 latency | Median end-to-end revision latency |
| p95 latency | Tail revision latency |
| Conflict rate | Rejected stale or conflicting updates |
| Commit success rate | Successful transactional updates |
| Retry count | Additional work caused by revision or conflict handling |
| Narrative coherence | Structured evaluation of accepted story revisions |
| CPU utilisation | Compute consumption by workloads |
| Memory utilisation | Memory consumption across nodes |
| Recovery time | Time required to resume after controlled failure |

### 15.3 Narrative coherence assessment

Narrative coherence should be evaluated using an explicit rubric rather than relying exclusively on a language model's subjective approval.

Potential dimensions include:

- Character continuity.
- Event consistency.
- Causal relationships.
- Temporal consistency.
- Contradiction detection.
- Alignment with user requirements.

The scoring procedure should use documented criteria and repeatable prompts.

### 15.4 Concurrency experiments

Planned experiments include:

1. Concurrent revision requests against the same story version.
2. Stale proposal rejection.
3. Multiple users retrieving the latest committed state.
4. Agent interruption and recovery.
5. Horizontal scaling of agent workloads.
6. Database unavailability.
7. Network interruption.
8. Increasing concurrent request workloads.

### 15.5 Experimental reproducibility

Each experiment should record:

- Configuration and software versions.
- Workload size and concurrency.
- Number of trials.
- Initial story state.
- Coordination condition.
- Raw latency measurements.
- Commit and conflict outcomes.
- Resource utilisation.
- Failure and recovery observations.

Performance results must be measured and documented before any scalability or reliability improvement is claimed.

## 16. Security, Reliability and Operational Considerations

Security and reliability are important because the system combines external AI model APIs, distributed services and persistent user-generated content.

Current and planned safeguards include:

- API credentials stored outside source code.
- Kubernetes Secret-based configuration.
- Non-root container execution.
- Read-only container root filesystem.
- Explicit resource limits.
- Structured request validation.
- Transactional persistence.
- Version-based conflict detection.
- Health and readiness endpoints.
- Reproducible dependency installation.
- Auditable story event records.

The current environment is a research deployment rather than a production-grade high-availability platform.

Further work includes:

- Database backup and restore verification under failure drills.
- Stronger user authentication and authorisation.
- Optional Cloud SQL regional HA and measured failover.
- More comprehensive security testing.

Already in place on the GKE path: Secret Manager credentials, NetworkPolicy agent isolation, non-root read-only containers, and private nodes / private database IPs.

## 17. Limitations and Future Research

### 17.1 Distributed agent deployment

Independent agent Deployments with remote HTTP execution are implemented on GKE (`AGENT_EXECUTION_MODE=remote`). Comparative evaluation of local versus remote coordination overhead under load remains an experimental task.

### 17.2 Database availability

The default Cloud SQL configuration is zonal (`DB_AVAILABILITY=ZONAL`) and remains a single point of failure unless regional HA is enabled. Failover and restore procedures should still be measured and documented.

### 17.3 Coordination overhead

Proposal generation, critique, conflict rebase and version validation may increase response latency. Their performance impact requires comparison against simpler coordination approaches.

### 17.4 Model reliability

Language models can produce incomplete or inconsistent output. Structured schemas and critic feedback reduce some risks but do not guarantee semantic correctness.

### 17.5 Horizontal scaling

GKE HPA and node autoscaling are configured. Measured throughput and latency curves under controlled load still need to be recorded for the report (`scripts/load_test.py`).

### 17.6 User interface

The Storytelling Studio UI (`app/static/`) is available at `/` and uses SSE (`/stories/{id}/stream`) for live updates. Multi-user authentication and richer collaboration tooling remain out of scope.

### 17.7 Further research directions

- Multi-user collaborative story sessions with authentication.
- Comparative local vs remote agent latency studies.
- Database recovery and resilience experiments (including optional Cloud SQL regional HA).
- Comparative consistency and availability policies.
- Energy-aware workload scheduling.

## 18. Societal, Ethical and Environmental Considerations

The system uses generative AI to create narrative content. Its evaluation should consider:

- Harmful or biased generated content.
- Ownership and attribution of AI-generated material.
- Privacy of user prompts and narrative data.
- External model-provider data-handling policies.
- Reliability of generated information.
- Energy and compute costs of repeated agent execution.
- Resource efficiency during horizontal scaling.

Synthetic story data should be preferred for experiments.

External model API terms and data-handling policies should be reviewed before sending user-provided content.

Resource utilisation should be measured alongside throughput so that performance improvements are not evaluated independently of their computational cost.

## 19. Current Implementation Status

This table distinguishes completed implementation work from remaining engineering and research objectives.

| Workstream | Status |
|---|---|
| Research problem and architecture | Designed |
| Multipass / two-node K3s private cloud | Established (first iteration) |
| PostgreSQL persistent storage (K3s PVC) | Deployed and tested |
| FastAPI application (API `0.1.2`) | Implemented |
| Plot / Character / Critic agents | Implemented (gemini + mock) |
| LangGraph workflow + bounded revisions | Implemented and tested |
| Version-checked transactional commits (VPCC) | Implemented and tested |
| Agent provenance traces | Implemented and tested |
| Remote agent services + resilience | Implemented and tested |
| Commit-time conflict rebase | Implemented and tested |
| Storytelling Studio UI + SSE live updates | Implemented |
| Gemini model connectivity | Verified (`gemini-2.5-flash`) |
| GKE private VPC + Cloud SQL manifests/scripts | Implemented |
| Independent agent deployment on GKE | Implemented (HPA 2–4) |
| Monitoring / dynamic scaling tooling | Configured (measure under load) |
| Comparative performance experiments | Pending measured results |
| Final demonstration and critical review | Pending |

**Implementation status is not equivalent to research validation.** A working component does not establish a performance improvement until the corresponding experiment has been conducted.

## 20. Research Reproducibility and Evidence

The repository is intended to maintain a reproducible record of:

- Application source code.
- Dependency versions and hashes.
- Container build instructions.
- Kubernetes configuration.
- Database schema and migrations.
- Automated test results.
- Experimental configurations.
- Raw measurements and analysis.
- Architecture and deployment evidence.

Experimental reports should include sufficient configuration and workload information to allow another researcher to reproduce the evaluation.

## 21. Project Information

**Project:** Consistency-Aware Distributed Multi-Agent Storytelling Cloud

**Module:** CO4219 / CO7219 — Internet and Cloud Computing

**Team perspectives** (see `docs/team/`):

| Contributor | Focus |
|---|---|
| Vignesh Murugesan | Architecture and GCP platform |
| Nancy Amalya Amalraj | GCP deployment, scaling, reliability and observability |
| Mohammed Alfaz Khadar | Multi-agent AI layer and LangGraph orchestration |
| Shayan Mohammed | Consistency, API, data and UI |

**Repository:**  
https://github.com/VIGNESH-MT/Distributed-multi-agent-storytelling-cloud

**Branch used for GCP work:** `dev-phase-gcp-1`

**Research areas:**

- Distributed systems.
- Autonomous multi-agent systems.
- Consistency-aware application design.
- Cloud-native infrastructure.
- Transactional state management.
- AI coordination and evaluation.
- Performance and fault-tolerance analysis.

## 22. AI Use and Academic Integrity

Generative AI tools may be used during software design, implementation, debugging and testing in accordance with the coursework's stated AI-use policy.

Their use should be explicitly disclosed in the coursework submission.

The assessed academic report must be written in the student's own words and comply with the module's requirements concerning AI-generated content, references and academic integrity.

---

<p align="center">
  <strong>Consistency-Aware Distributed Multi-Agent Storytelling Cloud</strong><br/>
  Researching autonomous collaboration, transactional shared state and distributed cloud execution.
</p>
