# SecureScan Architecture

SecureScan is a DevSecOps reference project: a small Flask scanning service packaged as a hardened container, deployable with Docker Compose or Kubernetes, and instrumented end to end with Prometheus and Grafana.

> The scan engine is simulated. Targets and findings are mock data and each scan returns random timings and counts, so the project shows the packaging, deployment and observability around a scanner rather than a real scanner.

---

## Components

```mermaid
flowchart LR
    U["User / API client"] --> APP

    subgraph APP["SecureScan service · Flask + Gunicorn :5000"]
        direction TB
        DASH["GET /<br/>dashboard"]
        API["GET /api/targets<br/>GET /api/vulnerabilities<br/>GET /api/stats"]
        SCAN["POST /api/scan/target_id"]
        HEALTH["GET /health"]
        MET["GET /metrics"]
    end

    PROM["Prometheus v2.51<br/>scrape every 15 s"] -- "scrape /metrics" --> MET
    GRAF["Grafana 10.4<br/>dashboards"] -- "PromQL" --> PROM
    OPS["Operator"] --> GRAF
```

## Metrics

| Metric | Type | Labels | Meaning |
|---|---|---|---|
| `securescan_scans_total` | Counter | `status` (`clean`, `vuln_found`) | Scans run |
| `securescan_scan_duration_seconds` | Histogram | | Time per scan |
| `securescan_active_scans` | Gauge | | Scans currently running |
| `securescan_vulnerabilities_total` | Counter | `severity` | Findings recorded |

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant A as SecureScan
    participant P as Prometheus
    participant G as Grafana

    C->>A: POST /api/scan/3
    A->>A: active_scans +1, run scan, observe duration
    A->>A: Increment scans_total and vulnerabilities_total
    A-->>C: target, duration, findings, status
    loop every 15 s
        P->>A: GET /metrics
    end
    G->>P: Query rates and histograms
```

## Container image

```mermaid
flowchart LR
    B["Stage 1 · builder<br/>python:3.12-slim<br/>pip install --prefix=/install"] --> R["Stage 2 · runtime<br/>python:3.12-slim<br/>copy packages + app.py only"]
    R --> U["Runs as non-root appuser"]
    U --> G["gunicorn 2 workers :5000"]
```

The multi-stage build keeps build tools out of the final image, and the service never runs as root.

## Deployment options

### Docker Compose

```mermaid
flowchart LR
    subgraph DC["docker-compose.yml"]
        A["app :5000<br/>restart unless-stopped<br/>healthcheck /health"]
        P["prometheus :9090<br/>monitoring/prometheus.yml"]
        G["grafana :3000<br/>volume grafana-data"]
        P --> A
        G --> P
    end
```

### Kubernetes

```mermaid
flowchart LR
    CL["Client"] --> SVC["Service securescan-service<br/>NodePort, port 80"]
    SVC --> P1["Pod 1<br/>:5000"]
    SVC --> P2["Pod 2<br/>:5000"]
    CM["ConfigMap securescan-config<br/>FLASK_ENV, APP_PORT"] -. "envFrom" .-> P1
    CM -. "envFrom" .-> P2
    DEP["Deployment securescan<br/>replicas: 2"] --> P1
    DEP --> P2
```

| Setting | Value |
|---|---|
| Replicas | 2 |
| Probes | Liveness and readiness on `/health` |
| Resources | Requests 64 Mi / 100m CPU, limits 128 Mi / 250m CPU |
| Image | `securescan-app:latest` with `imagePullPolicy: Never` (built locally, for example in minikube or kind) |

## CI/CD

No pipeline is configured yet. The natural next step is a workflow that builds the image, scans it (for example with Trivy), pushes it to a registry and applies the `k8s/` manifests.
