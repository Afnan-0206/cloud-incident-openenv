"""
core.py — Cloud Incident Response Environment.

Implements the OpenEnv-compliant CloudEnv class with reset/step logic,
reward shaping, dependency-aware restart validation, and step limits.
"""

from __future__ import annotations

import copy
from typing import Any

from env.data import get_scenario


# ---------------------------------------------------------------------------
# Pydantic-style plain dataclass (no external dep needed at runtime)
# ---------------------------------------------------------------------------

class ServerState:
    """Represents the runtime state of a single cloud server."""

    __slots__ = ("id", "status", "cpu", "latency", "dependencies")

    def __init__(
        self,
        id: str,
        status: str,
        cpu: int,
        latency: int,
        dependencies: list[str] | None = None,
    ) -> None:
        self.id = id
        self.status = status  # "RUNNING" | "ERROR"
        self.cpu = cpu
        self.latency = latency
        self.dependencies = dependencies or []

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "status": self.status,
            "cpu": self.cpu,
            "latency": self.latency,
            "dependencies": list(self.dependencies),
        }


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------

MAX_STEPS = 10


class CloudEnv:
    """OpenEnv-compliant cloud incident response environment."""

    def __init__(self) -> None:
        self.servers: dict[str, ServerState] = {}
        self.current_step: int = 0
        self.done: bool = False
        self.total_reward: float = 0.0
        self.scenario_name: str = ""

    # ---- helpers ----------------------------------------------------------

    def _observation(self) -> dict[str, Any]:
        return {
            "servers": [s.to_dict() for s in self.servers.values()],
        }

    def _all_running(self) -> bool:
        return all(s.status == "RUNNING" for s in self.servers.values())

    # ---- public API -------------------------------------------------------

    def reset(self, scenario: str = "easy") -> dict[str, Any]:
        """Load a scenario and return the initial observation."""
        self.scenario_name = scenario
        data = get_scenario(scenario)

        self.servers = {}
        for srv in data["servers"]:
            self.servers[srv["id"]] = ServerState(**srv)

        self.current_step = 0
        self.done = False
        self.total_reward = 0.0

        return {
            "observation": self._observation(),
            "reward": 0.0,
            "done": False,
            "info": {"scenario": scenario, "description": data["description"]},
        }

    def step(self, action: dict[str, Any]) -> dict[str, Any]:
        """Execute one action and return the resulting observation."""
        if self.done:
            return {
                "observation": self._observation(),
                "reward": 0.0,
                "done": True,
                "info": {"message": "Environment is done. Call reset()."},
            }

        self.current_step += 1
        reward = 0.0
        info: dict[str, Any] = {}

        command = action.get("command", "").upper()
        server_id = action.get("server_id", "")

        # --- Rule 5: invalid server_id -----------------------------------
        if server_id not in self.servers:
            reward -= 2.0
            info["error"] = f"Invalid server_id: {server_id}"
            self.total_reward += reward

            if self.current_step >= MAX_STEPS:
                self.done = True
                info["message"] = "Max steps reached."

            return {
                "observation": self._observation(),
                "reward": reward,
                "done": self.done,
                "info": info,
            }

        server = self.servers[server_id]

        if command == "RESTART":
            # --- Rule 4: restarting a healthy server ----------------------
            if server.status == "RUNNING":
                reward -= 1.0
                info["message"] = f"{server_id} is already RUNNING."

            # --- Rule 1 & 3: restarting an ERROR server -------------------
            elif server.status == "ERROR":
                # Check dependency order (Rule 3)
                deps_ok = True
                for dep_id in server.dependencies:
                    dep = self.servers.get(dep_id)
                    if dep and dep.status != "RUNNING":
                        deps_ok = False
                        break

                if not deps_ok:
                    # Rule 3: restarted before dependency is fixed
                    reward -= 2.0
                    info["error"] = (
                        f"Dependency not resolved: {server_id} depends on "
                        f"{server.dependencies} which are not all RUNNING."
                    )
                else:
                    # Rule 1: correct restart
                    server.status = "RUNNING"
                    server.cpu = max(15, server.cpu - 60)
                    server.latency = max(20, server.latency - 800)
                    reward += 2.0
                    info["message"] = f"{server_id} restarted successfully."

                    # Rule 2: dependency order bonus — if this server is a
                    # dependency of others and we fixed it first, that's good.
                    # We award +3 when a server with dependents is fixed
                    # before its dependents (i.e., dependents are still ERROR).
                    has_waiting_dependents = any(
                        server_id in s.dependencies and s.status == "ERROR"
                        for s in self.servers.values()
                    )
                    if has_waiting_dependents:
                        reward += 3.0
                        info["dependency_bonus"] = True
        else:
            reward -= 2.0
            info["error"] = f"Unknown command: {command}"

        self.total_reward += reward

        # --- Rule 6: all servers running ----------------------------------
        if self._all_running():
            reward += 10.0
            self.total_reward += 10.0
            self.done = True
            info["message"] = "All servers are RUNNING. Incident resolved!"

        # --- Rule 7: max steps --------------------------------------------
        if self.current_step >= MAX_STEPS and not self.done:
            self.done = True
            info["message"] = "Max steps reached."

        return {
            "observation": self._observation(),
            "reward": reward,
            "done": self.done,
            "info": info,
        }
