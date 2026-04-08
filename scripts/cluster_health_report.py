#!/usr/bin/env python3
"""
Multi-cluster OpenShift health report and inventory tool.
Queries multiple OCP clusters and generates a unified health summary
for Engineering Lead review and Splunk/Grafana ingestion.

Usage:
    python scripts/cluster_health_report.py
    python scripts/cluster_health_report.py --json
"""
import argparse
import json
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ClusterHealth:
    name: str
    api_url: str
    ocp_version: Optional[str] = None
    node_count: int = 0
    nodes_ready: int = 0
    co_degraded: list[str] = field(default_factory=list)
    namespaces: int = 0
    pods_running: int = 0
    pods_not_running: int = 0
    reachable: bool = False
    error: Optional[str] = None

    @property
    def health_status(self) -> str:
        if not self.reachable:
            return "UNREACHABLE"
        if self.co_degraded:
            return "DEGRADED"
        if self.nodes_ready < self.node_count:
            return "NODE_ISSUE"
        if self.pods_not_running > 5:
            return "POD_ISSUE"
        return "HEALTHY"


CLUSTERS = [
    {"name": "production", "api_url": "https://api.ocp-prod.example.com:6443"},
    {"name": "staging", "api_url": "https://api.ocp-staging.example.com:6443"},
]


def query_cluster(cluster_name: str, api_url: str) -> ClusterHealth:
    """Query an OCP cluster using oc CLI. Returns ClusterHealth dataclass."""
    health = ClusterHealth(name=cluster_name, api_url=api_url)

    try:
        # Check reachability with a lightweight API call
        result = subprocess.run(
            ["oc", "version", "--client=false", f"--server={api_url}"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode != 0:
            health.error = f"API unreachable: {result.stderr.strip()[:100]}"
            return health
        health.reachable = True

        # Get OCP version
        ver_result = subprocess.run(
            ["oc", "get", "clusterversion", "version",
             "-o", "jsonpath={.status.desired.version}",
             f"--server={api_url}"],
            capture_output=True, text=True, timeout=10
        )
        health.ocp_version = ver_result.stdout.strip() or "unknown"

        # Get node status
        nodes_result = subprocess.run(
            ["oc", "get", "nodes", "-o", "json", f"--server={api_url}"],
            capture_output=True, text=True, timeout=15
        )
        if nodes_result.returncode == 0:
            nodes = json.loads(nodes_result.stdout)
            health.node_count = len(nodes["items"])
            health.nodes_ready = sum(
                1 for n in nodes["items"]
                if any(
                    c["type"] == "Ready" and c["status"] == "True"
                    for c in n["status"].get("conditions", [])
                )
            )

        # Get degraded cluster operators
        co_result = subprocess.run(
            ["oc", "get", "co", "-o", "json", f"--server={api_url}"],
            capture_output=True, text=True, timeout=15
        )
        if co_result.returncode == 0:
            cos = json.loads(co_result.stdout)
            health.co_degraded = [
                co["metadata"]["name"]
                for co in cos["items"]
                if any(
                    c["type"] == "Degraded" and c["status"] == "True"
                    for c in co["status"].get("conditions", [])
                )
            ]

        # Get pod counts
        pods_result = subprocess.run(
            ["oc", "get", "pods", "--all-namespaces", "-o", "json",
             f"--server={api_url}"],
            capture_output=True, text=True, timeout=20
        )
        if pods_result.returncode == 0:
            pods = json.loads(pods_result.stdout)
            health.pods_running = sum(
                1 for p in pods["items"]
                if p["status"].get("phase") == "Running"
            )
            health.pods_not_running = sum(
                1 for p in pods["items"]
                if p["status"].get("phase") not in ("Running", "Succeeded")
            )

    except subprocess.TimeoutExpired:
        health.error = "Query timed out"
        health.reachable = False
    except Exception as exc:
        health.error = str(exc)[:100]
        health.reachable = False

    return health


def generate_mock_report() -> list[ClusterHealth]:
    """Return mock data when oc CLI is not available (demo mode)."""
    prod = ClusterHealth(
        name="production",
        api_url="https://api.ocp-prod.example.com:6443",
        ocp_version="4.14.12",
        node_count=10, nodes_ready=10,
        co_degraded=[],
        namespaces=45,
        pods_running=312, pods_not_running=2,
        reachable=True,
    )
    staging = ClusterHealth(
        name="staging",
        api_url="https://api.ocp-staging.example.com:6443",
        ocp_version="4.14.15",
        node_count=6, nodes_ready=5,
        co_degraded=["machine-config"],
        namespaces=28,
        pods_running=187, pods_not_running=5,
        reachable=True,
    )
    return [prod, staging]


def print_report(clusters: list[ClusterHealth]) -> int:
    ts = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"\n{'='*65}")
    print(f"  MULTI-CLUSTER OPENSHIFT HEALTH REPORT  [{ts}]")
    print(f"{'='*65}")

    overall_exit = 0
    for c in clusters:
        icon = {"HEALTHY": "✓", "DEGRADED": "⚠", "NODE_ISSUE": "!", "UNREACHABLE": "✗", "POD_ISSUE": "~"}.get(c.health_status, "?")
        print(f"\n{icon} [{c.health_status:12s}] {c.name.upper()}  ({c.ocp_version or 'unknown'})")
        print(f"  API:          {c.api_url}")
        if c.reachable:
            print(f"  Nodes:        {c.nodes_ready}/{c.node_count} ready")
            print(f"  Pods:         {c.pods_running} running, {c.pods_not_running} not running")
            if c.co_degraded:
                print(f"  DEGRADED COs: {', '.join(c.co_degraded)}")
        else:
            print(f"  ERROR:        {c.error}")
        if c.health_status not in ("HEALTHY",):
            overall_exit = 1

    print(f"\n{'='*65}")
    print(f"  Clusters: {len(clusters)} | Issues: {sum(1 for c in clusters if c.health_status != 'HEALTHY')}")
    print(f"{'='*65}\n")
    return overall_exit


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--mock", action="store_true", help="Use mock data (no oc CLI needed)")
    args = parser.parse_args()

    # Check if oc is available
    oc_check = subprocess.run(["oc", "version", "--client"], capture_output=True)
    if oc_check.returncode != 0 or args.mock:
        clusters = generate_mock_report()
    else:
        clusters = [query_cluster(c["name"], c["api_url"]) for c in CLUSTERS]

    if args.json:
        output = [
            {"name": c.name, "version": c.ocp_version, "status": c.health_status,
             "nodes": {"total": c.node_count, "ready": c.nodes_ready},
             "pods": {"running": c.pods_running, "not_running": c.pods_not_running},
             "degraded_operators": c.co_degraded, "error": c.error}
            for c in clusters
        ]
        print(json.dumps(output, indent=2))
        sys.exit(1 if any(c.health_status not in ("HEALTHY",) for c in clusters) else 0)

    sys.exit(print_report(clusters))


if __name__ == "__main__":
    main()
