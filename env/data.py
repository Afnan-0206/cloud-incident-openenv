"""
data.py — Scenario definitions for the Cloud Incident Response Environment.

Each scenario defines a set of servers with initial states, dependencies,
and metadata used by the environment to simulate cloud infrastructure failures.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# Scenario catalogue
# ---------------------------------------------------------------------------

SCENARIOS: dict[str, dict[str, Any]] = {
    # ------------------------------------------------------------------
    # EASY — 2 servers, 1 failure, no dependencies
    # ------------------------------------------------------------------
    "easy": {
        "description": "Single server failure with no dependencies.",
        "servers": [
            {
                "id": "server-1",
                "status": "RUNNING",
                "cpu": 25,
                "latency": 40,
                "dependencies": [],
            },
            {
                "id": "server-2",
                "status": "ERROR",
                "cpu": 92,
                "latency": 1200,
                "dependencies": [],
            },
        ],
    },
    # ------------------------------------------------------------------
    # MEDIUM — 3 servers, 2 failures, simple dependency chain
    # ------------------------------------------------------------------
    "medium": {
        "description": "Two failures with a simple dependency chain (server-3 depends on server-2).",
        "servers": [
            {
                "id": "server-1",
                "status": "RUNNING",
                "cpu": 20,
                "latency": 30,
                "dependencies": [],
            },
            {
                "id": "server-2",
                "status": "ERROR",
                "cpu": 88,
                "latency": 950,
                "dependencies": [],
            },
            {
                "id": "server-3",
                "status": "ERROR",
                "cpu": 75,
                "latency": 800,
                "dependencies": ["server-2"],
            },
        ],
    },
    # ------------------------------------------------------------------
    # HARD — 4 servers, cascading failures, dependency graph A → B → C
    # ------------------------------------------------------------------
    "hard": {
        "description": (
            "Cascading failures across a dependency graph "
            "(server-2 -> server-3 -> server-4) with high CPU and latency."
        ),
        "servers": [
            {
                "id": "server-1",
                "status": "RUNNING",
                "cpu": 15,
                "latency": 25,
                "dependencies": [],
            },
            {
                "id": "server-2",
                "status": "ERROR",
                "cpu": 95,
                "latency": 1500,
                "dependencies": [],
            },
            {
                "id": "server-3",
                "status": "ERROR",
                "cpu": 90,
                "latency": 1300,
                "dependencies": ["server-2"],
            },
            {
                "id": "server-4",
                "status": "ERROR",
                "cpu": 85,
                "latency": 1100,
                "dependencies": ["server-3"],
            },
        ],
    },
}


def get_scenario(name: str) -> dict[str, Any]:
    """Return a deep copy of a scenario by name.

    Raises ``KeyError`` if the scenario does not exist.
    """
    import copy

    if name not in SCENARIOS:
        raise KeyError(
            f"Unknown scenario '{name}'. Available: {list(SCENARIOS.keys())}"
        )
    return copy.deepcopy(SCENARIOS[name])
