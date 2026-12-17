# SecureScan

A security scanning service packaged with Docker, Kubernetes manifests and a Prometheus + Grafana monitoring stack. It is a DevSecOps reference: the scan engine is simulated, and the focus is on hardened packaging, deployment and observability.

## Architecture

```mermaid
flowchart LR
    U["Client"] --> S["SecureScan<br/>Flask + Gunicorn :5000"]
    P["Prometheus"] -- "scrape /metrics" --> S
    G["Grafana"] --> P
    D["Docker Compose or<br/>Kubernetes, 2 replicas"] -. "runs" .-> S
```

See **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** for the endpoints, metrics, container build and both deployment options.

## Run it

```bash
# Docker Compose: app :5000, Prometheus :9090, Grafana :3000
docker compose up --build

# Kubernetes (local cluster such as minikube)
docker build -t securescan-app:latest ./app
kubectl apply -f k8s/
```

Change the Grafana admin password in `docker-compose.yml` before using it anywhere other than locally.
