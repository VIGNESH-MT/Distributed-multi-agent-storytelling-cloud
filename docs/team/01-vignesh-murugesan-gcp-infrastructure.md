# Perspective 1 — Architecture & GCP Cloud Platform

**Contributor:** Vignesh Murugesan  
**Focus:** Overall architecture, research framing, and GCP cloud platform  
**Project:** Consistency-Aware Distributed Multi-Agent Storytelling Cloud  
**Module:** CO4219 / CO7219 — Internet and Cloud Computing

> This README describes the architecture and GCP platform work contributed by Vignesh Murugesan.  
> Related perspectives: Nancy Amalya Amalraj (GCP deployment and operations), Mohammed Alfaz Khadar (multi-agent orchestration), Shayan Mohammed (consistency, API and data).

| # | Perspective | Contributor | File |
|---|---|---|---|
| **1** | **Architecture & GCP platform** | **Vignesh Murugesan** | **this file** |
| 2 | GCP deployment, scaling, reliability & observability | Nancy Amalya Amalraj | [`02-nancy-amalya-amalraj-gcp-deployment-scaling.md`](02-nancy-amalya-amalraj-gcp-deployment-scaling.md) |
| 3 | Multi-agent AI layer & LangGraph orchestration | Mohammed Alfaz Khadar | [`03-mohammed-alfaz-khadar-multi-agent-orchestration.md`](03-mohammed-alfaz-khadar-multi-agent-orchestration.md) |
| 4 | Shared-state consistency, API, data & UI | Shayan Mohammed | [`04-shayan-mohammed-consistency-api-data.md`](04-shayan-mohammed-consistency-api-data.md) |

---

## 1. Scope of this perspective

This perspective covers:

1. **Research problem, hypothesis and objectives** for the whole project.
2. **End-to-end system architecture** (logical layers, CAP trade-offs, VPCC design intent).
3. **Private-cloud evolution:** Multipass/K3s first iteration → Google Cloud virtual private cloud.
4. **GCP platform provisioning:** VPC, GKE, Cloud SQL, Artifact Registry, Cloud Build, IAM, Secret Manager, NAT, static IP, teardown and cost control.
5. **Container image design** (`Containerfile`) and reproducible build path.
6. **Integration points** with the deployment, agent and consistency perspectives.
7. **Repository structure, documentation baseline and reproducibility expectations.**

Covered in the other perspectives:

- Kubernetes manifests, HPA, load tests and monitoring → Nancy Amalya Amalraj.
- Agent prompts, LangGraph graph nodes, remote agent clients → Mohammed Alfaz Khadar.
- Conditional SQL commits, REST routes, UI → Shayan Mohammed.

---

## 2. Project overview

The **Consistency-Aware Distributed Multi-Agent Storytelling Cloud** investigates how autonomous AI agents can collaboratively generate, evaluate and revise a shared narrative while running inside a private cloud.

Storytelling is split into specialised agent roles. A coordination layer sequences them. PostgreSQL holds the authoritative, version-controlled story. The cloud layer schedules containers, scales them and keeps networking private.

Five engineering domains are combined:

- **Distributed systems** — multi-zone deployment, inter-service communication, workload coordination.
- **Multi-agent AI** — role-specialised autonomous agents.
- **Application orchestration** — LangGraph workflow and bounded revision.
- **Data consistency** — transactional updates and version conflict detection.
- **Cloud infrastructure** — GCP virtual private cloud, containerisation, Kubernetes and managed storage.

**Primary research question:**  
How do agent coordination and shared-state consistency mechanisms affect narrative coherence, throughput, latency, scalability and fault tolerance in a distributed multi-agent storytelling system?

**Hypothesis:**  
Explicit agent coordination plus version-controlled transactional commits should reduce conflicting narrative modifications, at the cost of coordination overhead that must be measured experimentally.

---

## 3. End-to-end architecture

```mermaid
flowchart TB
    U["Users / Story Clients"] --> LB["Global HTTP Load Balancer"]

    subgraph ACCESS["Application access"]
        API["FastAPI Gateway + Storytelling Studio"]
    end

    subgraph ORCH["Application orchestration"]
        LG["LangGraph Coordinator"]
    end

    subgraph AGENTS["Autonomous agents"]
        P["Plot Agent"]
        C["Character Agent"]
        R["Critic Agent"]
    end

    subgraph CONSIST["Consistency"]
        VC["Version validation"]
        TX["Transactional commit"]
    end

    subgraph DATA["Persistent data"]
        DB[("Cloud SQL PostgreSQL 16<br/>canonical story + events")]
    end

    subgraph PLATFORM["GCP private cloud platform"]
        VPC["VPC + private nodes"]
        GKE["Regional GKE"]
        AR["Artifact Registry"]
        NAT["Cloud NAT"]
        SM["Secret Manager"]
    end

    LB --> API --> LG
    LG --> P --> C --> R
    R --> VC --> TX --> DB
    PLATFORM -.-> API
    PLATFORM -.-> P
    PLATFORM -.-> C
    PLATFORM -.-> R
    PLATFORM -.-> DB
```

Two orchestration mechanisms are kept distinct:

| Mechanism | Responsibility |
|---|---|
| **GKE / Kubernetes** | Where containers run, how they scale, how they fail |
| **LangGraph** | Which agent runs next and when revision stops |

---

## 4. GCP platform architecture

The first private cloud used Multipass + two-node K3s. The production research target is a **GCP virtual private cloud**: private nodes, private database, one public load-balancer entry point.

```mermaid
flowchart TB
    DEV["Developer / Cloud Shell"] --> SCRIPTS["scripts/gcp/01-provision.sh<br/>scripts/gcp/02-build.sh<br/>scripts/gcp/99-teardown.sh"]

    subgraph GCP["Google Cloud project"]
        AR["Artifact Registry"]
        CB["Cloud Build"]
        SM["Secret Manager"]
        IAM["Least-privilege node SA"]
        IP["Global static IP"]

        subgraph VPC["storytelling-vpc — europe-west2"]
            GKE["Regional GKE<br/>private nodes · 3 zones · autoscaling 3–4"]
            NAT["Cloud Router + Cloud NAT"]
            PSA["Private Service Access"]
            SQL[("Cloud SQL PostgreSQL 16<br/>private IP only")]
        end
    end

    SCRIPTS --> CB --> AR
    AR -.-> GKE
    SM -.-> GKE
    IAM --> GKE
    GKE --> PSA --> SQL
    GKE --> NAT --> GEM["Gemini API"]
    IP --> LB["Load balancer (attached by Ingress)"]
```

### 4.1 Resource inventory

| Layer | Resource | Configuration | Why |
|---|---|---|---|
| Network | VPC `storytelling-vpc` | Subnet `10.10.0.0/20`, pods `10.20.0.0/16`, services `10.30.0.0/20`, Private Google Access | Isolated VPC-native cluster |
| Egress | Cloud Router + Cloud NAT | Auto-allocated external IPs | Private nodes can call Gemini |
| Private DB path | Private Service Access | Reserved `/20` + `servicenetworking` peering | Cloud SQL reachable only privately |
| Database | Cloud SQL PostgreSQL 16 | `db-g1-small`, SSD 10 GB, backups 02:00, no public IP, ZONAL (or REGIONAL HA) | Managed canonical store |
| Compute | Regional GKE `storytelling-gke` | `e2-standard-2`, 3 zones, autoscaling 3–4 nodes | Multi-zone fault tolerance within free-trial 8 vCPU limit |
| Hardening | GKE options | Private nodes, Dataplane V2, Workload Identity, Shielded nodes | Defence in depth; Dataplane V2 enables NetworkPolicy |
| Registry / build | Artifact Registry + Cloud Build | Docker repo `storytelling`, `cloudbuild.yaml` | Reproducible image distribution |
| Identity | SA `storytelling-gke-nodes` | Logging, monitoring, autoscaling metrics, Artifact Registry reader | Least privilege |
| Secrets | Secret Manager | `storytelling-db-password`, `gemini-api-key` | No credentials in git |
| Public entry | Global static IP `storytelling-ip` | Reserved at provision time | Stable endpoint for the Ingress |

### 4.2 Files in this perspective

| File | Purpose |
|---|---|
| `scripts/gcp/config.env.example` | Project, region, ranges, node type, DB tier, build method |
| `scripts/gcp/common.sh` | Shared helpers (`log`, `exists`, `retry`, `grant_project_role`, `db_private_ip`) |
| `scripts/gcp/01-provision.sh` | Idempotent platform provisioning |
| `scripts/gcp/02-build.sh` | Cloud Build / Docker image push |
| `scripts/gcp/99-teardown.sh` | Full cost-stopping teardown |
| `cloudbuild.yaml`, `.gcloudignore` | Build pipeline and upload filter |
| `Containerfile` | Python 3.12-slim, hash-locked deps, non-root UID 10001 |
| Root research README framing | Problem, hypothesis, architecture narrative |

---

## 5. Provisioning, cost control and verification

`01-provision.sh` is idempotent. Order: APIs → VPC/subnet → Router/NAT → Private Service Access → DB password in Secret Manager → Cloud SQL → Artifact Registry → node SA → static IP → regional private GKE.

```bash
cp scripts/gcp/config.env.example scripts/gcp/config.env
# set PROJECT_ID
chmod +x scripts/gcp/*.sh
./scripts/gcp/01-provision.sh    # ~25 min
./scripts/gcp/02-build.sh        # ~5 min
# then: ./scripts/gcp/03-deploy.sh
```

**Cost control:**

- Defaults fit free-trial **8 vCPU** limit (max 4 × `e2-standard-2`).
- Rough running cost about **10 USD per day**; set a budget alert before provisioning.
- Tear down whenever work stops for more than a day: `./scripts/gcp/99-teardown.sh`.

**Platform verification checklist:**

| Check | Expected |
|---|---|
| `kubectl get nodes -L topology.kubernetes.io/zone` | 3 Ready nodes in 3 zones |
| Cloud SQL IPs | Private only |
| VPC peering | `servicenetworking` present |
| Artifact Registry | `storytelling-app` image tags |
| Static IP | Reserved and printable |
| Secrets | `storytelling-db-password` exists |

---

## 6. Interfaces with the other perspectives

| Contributor | Interface |
|---|---|
| **Nancy Amalya Amalraj** | Cluster credentials, Cloud SQL private IP, image URI, static IP name, secrets, Dataplane V2 and Managed Prometheus for deploy/scale/observe work |
| **Mohammed Alfaz Khadar** | Gemini egress (Cloud NAT), `gemini-api-key` secret and the single image that contains agent services |
| **Shayan Mohammed** | Cloud SQL PostgreSQL 16 with SSL and connection-budget constraints for version-checked commits and the API surface |

---

## 7. Status, limitations and reporting rules

- Platform scripts are written for Cloud Shell; first real-project runs may need small fixes in `scripts/gcp/`.
- Zonal Cloud SQL is a single point of failure unless `DB_AVAILABILITY=REGIONAL` is chosen.
- Platform readiness is **not** the same as research validation: performance claims need measured experiments and evidence.
- Optimistic concurrency and agent coordination are designed here; specialised implementation lives in the other perspectives.

### Troubleshooting (platform)

| Symptom | Fix |
|---|---|
| CPU quota exceeded | Lower `MAX_NODES` or upgrade billing |
| `master-ipv4-cidr` error | Add `--master-ipv4-cidr 172.16.0.32/28` to cluster create |
| Cloud Build permission error | Set `BUILD_WITH=docker` and re-run `02-build.sh` |
| ImagePullBackOff | Re-run `02-build.sh`; confirm node SA Artifact Registry reader role |

---

## 8. Technologies

Google Cloud (VPC, Cloud Router, Cloud NAT, Private Service Access, GKE, Cloud SQL, Artifact Registry, Cloud Build, Secret Manager, IAM, Logging/Monitoring), `gcloud`, `kubectl`, Bash, Docker/OCI, Python 3.12 application packaging.

---

**Author of this perspective:** Vignesh Murugesan — architecture and GCP cloud platform.  
**Module:** CO4219 / CO7219 — Internet and Cloud Computing.
