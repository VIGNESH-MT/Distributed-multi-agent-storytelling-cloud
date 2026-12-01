# Perspective 2 — GCP Deployment, Scaling, Reliability & Observability

**Contributor:** Nancy Amalya Amalraj  
**Focus:** Making the cloud system run, scale, survive failure and produce evidence  
**Project:** Consistency-Aware Distributed Multi-Agent Storytelling Cloud  
**Module:** CO4219 / CO7219 — Internet and Cloud Computing

> This README describes the GCP deployment, scaling, reliability and observability work contributed by Nancy Amalya Amalraj.  
> Related perspectives: Vignesh Murugesan (architecture and GCP platform), Mohammed Alfaz Khadar (multi-agent orchestration), Shayan Mohammed (consistency, API and data).

| # | Perspective | Contributor | File |
|---|---|---|---|
| 1 | Architecture & GCP platform | Vignesh Murugesan | [`01-vignesh-murugesan-gcp-infrastructure.md`](01-vignesh-murugesan-gcp-infrastructure.md) |
| **2** | **GCP deployment, scaling, reliability & observability** | **Nancy Amalya Amalraj** | **this file** |
| 3 | Multi-agent AI layer & LangGraph orchestration | Mohammed Alfaz Khadar | [`03-mohammed-alfaz-khadar-multi-agent-orchestration.md`](03-mohammed-alfaz-khadar-multi-agent-orchestration.md) |
| 4 | Shared-state consistency, API, data & UI | Shayan Mohammed | [`04-shayan-mohammed-consistency-api-data.md`](04-shayan-mohammed-consistency-api-data.md) |

---

## 1. Scope of this perspective

This perspective covers:

1. **All GKE workload manifests** under `k8s/gke/` (namespace, quotas, config, network policy, agents, API, Ingress, migration Job).
2. **Deploy automation** (`scripts/gcp/03-deploy.sh`): render, secrets, migrate, roll out, verify.
3. **Independent service topology** — API + Plot + Character + Critic as separately deployable, separately scalable units.
4. **Dynamic scaling** — HorizontalPodAutoscalers, scale behaviour, interaction with cluster autoscaling.
5. **Reliability engineering** — probes, PDBs, topology spread, rolling updates, graceful drain, connection-retry policy for agent calls.
6. **Quality of service & pod security** — requests/limits, ResourceQuota, LimitRange, non-root/read-only/NetworkPolicy.
7. **Unified public entry** — GCE Ingress, BackendConfig, NEG health checks, long request timeouts.
8. **Experimental evidence for the cloud** — `scripts/load_test.py`, concurrency/throughput/fault scenarios, monitoring for the report and video.
9. **Operational runbooks** — verification, troubleshooting, mock-vs-Gemini switch without rebuild.

The GCP platform underneath is covered in Vignesh’s perspective. Agent logic and the consistency/API layer are covered in Mohammed’s and Shayan’s perspectives.

---

## 2. Deployed architecture

```mermaid
flowchart TB
    U["Users · browser · load_test.py"] --> LB["Global HTTP Load Balancer<br/>static IP · NEGs · /health/ready"]

    subgraph NS["Namespace storytelling"]
        Q["ResourceQuota + LimitRange"]
        API["storytelling-api<br/>HPA 2–4 · PDB min 1"]
        P["plot-agent HPA 2–4"]
        C["character-agent HPA 2–4"]
        R["critic-agent HPA 2–4"]
        MJ["migrate Job · alembic"]
        NP{{"NetworkPolicy<br/>agents ← API only"}}
    end

    SQL[("Cloud SQL")]
    NAT["Cloud NAT"] --> GEM["Gemini API"]

    LB --> API
    API --> NP --> P
    NP --> C
    NP --> R
    API --> SQL
    MJ --> SQL
    P --> NAT
    C --> NAT
    R --> NAT
```

### 2.1 Requirements → implementation

| Requirement | Implementation |
|---|---|
| Independent services | One Deployment + ClusterIP Service per agent and for the API |
| Service discovery | Kubernetes DNS (`storytelling-*-agent:8000`) via ConfigMap |
| One service for users | Stateless API behind one static IP / Ingress |
| Dynamic scaling | HPA CPU target 60, 2–4 replicas per workload; Deployments omit `spec.replicas` |
| Fault tolerance | Zone/host spread, probes, PDB `minAvailable: 1`, rolling updates `maxUnavailable: 0` |
| QoS | Requests/limits + namespace ResourceQuota / LimitRange |
| Security | Non-root 10001, read-only root FS, drop ALL caps, no SA token, NetworkPolicy |
| Long agentic requests | Backend timeout 900 s; termination grace 270 s (agents) / 330 s (API) |

---

## 3. Files in this perspective

| File | Purpose |
|---|---|
| `k8s/gke/00-namespace.yaml` | `storytelling` namespace |
| `k8s/gke/10-governance.yaml` | ResourceQuota + LimitRange |
| `k8s/gke/20-config.yaml` | ConfigMap (DB SSL, agent URLs, remote mode, provider, mock CPU) |
| `k8s/gke/30-network-policy.yaml` | Agents accept traffic only from the API |
| `k8s/gke/40-agents.yaml` | Plot / Character / Critic Deployment + Service + HPA + PDB |
| `k8s/gke/50-api.yaml` | API Deployment, BackendConfig, Service (NEG), HPA, PDB |
| `k8s/gke/60-ingress.yaml` | GCE Ingress on reserved static IP |
| `k8s/gke/jobs/migrate.yaml` | Alembic migration Job |
| `scripts/gcp/03-deploy.sh` | Full deploy pipeline |
| `scripts/load_test.py` | Conflict and throughput experiments |

---

## 4. Deploy pipeline and key decisions

```mermaid
flowchart LR
    A["Read image · DB IP · secrets"] --> B["Render placeholders"] --> C["Namespace + Secrets"]
    C --> D["Quota · Config · NetworkPolicy"] --> E["Migration Job"]
    E --> F{"Succeeded?"}
    F -- yes --> G["Agents · API · Ingress"] --> H["Rollout wait · print URL"]
    F -- no --> X["Stop with logs"]
```

- Secrets applied with dry-run client + apply (idempotent).
- Config hash annotation forces rollout when ConfigMap/secrets change.
- Migrations must succeed before workloads are applied.
- `AGENT_PROVIDER=mock|gemini` switches without rebuild — useful for cost-controlled scaling experiments.

**Scaling:** HPA owns replica count; cluster autoscaler adds nodes if pods are Pending. Connection pools (`DB_POOL_SIZE=3`, `DB_MAX_OVERFLOW=2`) keep 4 API replicas within Cloud SQL budgets.

**Resilience:** topology spread by zone and host; `preStop` drain sleeps; remote agent HTTP retries **connections only** so LLM work is not duplicated during pod replacement.

---

## 5. Run, verify and experiment

Prerequisite: `01-provision.sh` and `02-build.sh` completed.

```bash
./scripts/gcp/03-deploy.sh
STATIC_IP=$(gcloud compute addresses describe storytelling-ip --global --format='value(address)')
curl http://$STATIC_IP/health
curl http://$STATIC_IP/health/ready
```

First load balancer takes 5–10 minutes (404/502 until ready).

### 5.1 Verification

```bash
kubectl -n storytelling get pods -o wide
kubectl -n storytelling get hpa
kubectl -n storytelling describe ingress storytelling
```

A successful agentic revision must show `"execution_location":"remote"` in every provenance trace — proof that agents ran as separate containers.

### 5.2 Experiments

| ID | Experiment | Tooling | Expected evidence |
|---|---|---|---|
| E1 | Concurrent writers | `load_test.py conflict --clients 5` | 1 committed, rest 409, `"consistent": true` |
| E2 | Dynamic scaling | mock + `MOCK_AGENT_CPU_MS=300` + throughput load | HPA 2→4; latency/throughput curves |
| E3 | Agent pod failure | delete critic pod | Replacement; other replica keeps serving |
| E4 | Node drain | `kubectl drain` / `uncordon` | Reschedule across zones; PDB holds ≥1 |
| E5 | DB failover | only if REGIONAL Cloud SQL | Brief write refusal then recovery |

**Reporting rule:** mock-based numbers are **synthetic**. They measure infrastructure/coordination, not narrative quality. Store raw JSON under `experiments/` before teardown.

### 5.3 Monitoring (report/video)

- Kubernetes Engine > Workloads charts  
- Cluster Observability tab  
- Metrics Explorer: `kubernetes.io/container/cpu/core_usage_time` by `container_name`  
- Logs Explorer: namespace `storytelling`  
- Live: `kubectl -n storytelling get hpa -w`

---

## 6. Interfaces with the other perspectives

| Direction | Interface |
|---|---|
| **From Vignesh** | Cluster, private DB IP, image URI, static IP, secrets, Dataplane V2, Managed Prometheus |
| **From Mohammed** | Agent entry points (`plot` / `character` / `critic` apps), `/propose` & `/evaluate`, `/health/*` |
| **From Shayan** | `app.api.main:app`, readiness against DB, Alembic migration command, pool settings |
| **To the report** | Experiment JSON, screenshots, scaling and fault evidence |

---

## 7. Status, limitations and troubleshooting

- Manifests and `03-deploy.sh` may need small first-run fixes against a real project.
- CPU-based HPA under-reacts for Gemini-bound latency; mock + synthetic CPU exists to exercise scaling deterministically.
- Spreading is best-effort (`ScheduleAnyway`).
- HTTP Ingress only (no TLS/custom domain yet).
- Overall availability is still bounded by Cloud SQL (zonal unless REGIONAL).

| Symptom | Fix |
|---|---|
| 404/502 after first deploy | Wait for LB health checks |
| Migration fails | Check PSA + Cloud SQL IP in ConfigMap; read Job logs |
| Agentic 502 | Agent logs; Gemini key / rate limits |
| HPA `<unknown>` | Wait about 1 min for metrics |
| Pods Pending | Quota / CPU; describe pod and ResourceQuota |

---

## 8. Technologies

Kubernetes (Deployments, Services, Jobs, HPA, PDB, NetworkPolicy, ResourceQuota, LimitRange, Ingress/BackendConfig), GKE, Cloud Load Balancing (NEGs), Cloud Monitoring/Logging, Managed Prometheus, Bash, Python/`httpx` load generation.

---

**Author of this perspective:** Nancy Amalya Amalraj — GCP deployment, scaling, reliability and observability.  
**Module:** CO4219 / CO7219 — Internet and Cloud Computing.
