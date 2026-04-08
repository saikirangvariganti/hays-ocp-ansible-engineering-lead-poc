# hays-ocp-ansible-engineering-lead-poc

**OCP Engineering Lead Tooling POC** — Hays Specialist Recruitment (Engineering Lead OCP, Ansible)

Demonstrates OpenShift platform engineering leadership capabilities: Ansible Collection for OCP Day-2 operations, ArgoCD multi-cluster ApplicationSet with OPA/Gatekeeper admission policies, OpenTelemetry observability, and Python multi-cluster health reporting.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│              Multi-Cluster OpenShift Architecture               │
│   Cluster A (Production)      Cluster B (Staging)               │
│   ┌──────────────────┐        ┌──────────────────┐              │
│   │  OCP 4.x + ACM   │        │  OCP 4.x + ACM   │              │
│   │  OPA/Gatekeeper  │        │  OPA/Gatekeeper  │              │
│   │  oTel Collector  │        │  oTel Collector  │              │
│   └──────────────────┘        └──────────────────┘              │
│           ↑ ArgoCD ApplicationSet (GitOps sync)                 │
└─────────────────────────────────────────────────────────────────┘
              ↑ Ansible AWX / Tower
┌─────────────────────────────────────────────────────────────────┐
│   OCP Day-2 Operations: upgrades, RBAC, cert rotation, scaling  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Repository Structure

```
hays-ocp-ansible-engineering-lead-poc/
├── .github/workflows/
│   └── platform-ops-pipeline.yml    # CI: lint, test, argocd validate
├── ansible/collections/ocp_operations/
│   └── roles/
│       ├── cluster-upgrade/tasks/main.yml   # OCP upgrade automation
│       └── rbac-enforce/tasks/main.yml      # RBAC policy enforcement
├── argocd/applicationset/
│   └── multi-cluster-appset.yaml    # ApplicationSet across prod/staging
├── opa-gatekeeper/constraints/
│   ├── require-resource-limits.yaml # Admission: enforce resource limits
│   └── deny-privileged-containers.yaml
├── otel/collector/
│   └── otelcol-daemonset.yaml       # OpenTelemetry collector DaemonSet
├── scripts/
│   └── cluster_health_report.py     # Multi-cluster health + inventory
└── requirements.txt
```

---

## Key Capabilities Demonstrated

| Capability | Implementation |
|---|---|
| **Ansible OCP Day-2** | Collection roles for cluster upgrades (via MCO) and RBAC enforcement |
| **ArgoCD multi-cluster** | ApplicationSet distributing workloads across prod/staging clusters |
| **OPA/Gatekeeper** | Admission policies: resource limits required, privileged containers denied |
| **OpenTelemetry** | Collector DaemonSet forwarding metrics/logs to Grafana/Splunk |
| **Engineering leadership** | Architecture documentation, runbooks, ADR patterns |
| **Python tooling** | Multi-cluster health report and inventory reconciliation |

---

## Tech Stack

- **Platform:** Red Hat OpenShift 4.x, Kubernetes, ACM
- **Automation:** Ansible AWX/Tower, Ansible Collections
- **GitOps:** ArgoCD ApplicationSet, Helm 3
- **Policy:** OPA/Gatekeeper (admission control)
- **Observability:** OpenTelemetry, Grafana, Splunk
- **Storage:** Pure Storage FlashArray CSI
- **IaC:** Terraform (VMware vSphere provider)
- **Scripting:** Python 3.11, Bash
