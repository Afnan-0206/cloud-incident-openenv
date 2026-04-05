"""
env/core.py — OpenEnv-compliant CloudEnv.

Observation schema (server-centric, matching validate.py):
  {
    "servers": [
      {"id": str, "status": "RUNNING"|"ERROR", "cpu": int, "latency": int, "dependencies": [str]}
    ]
  }

Action schema:
  {"command": "RESTART", "server_id": str}

Reward rules:
  Rule 1: Restart ERROR server (no blocked deps) → +2
  Rule 2: Restarting dep unblocks waiting dependents → +3 per waiting server
  Rule 3: Restart server whose dep is still ERROR → -2
  Rule 4: Restart RUNNING server → -1
  Rule 5: Invalid server_id → -2
  Rule 6: All servers RUNNING → +10 bonus, done=True
  Rule 7: Max 10 steps → done=True

All reset() and step() calls return:
  {"observation": {...}, "reward": float, "done": bool, "info": {...}}
"""

from typing import Dict, Any, List

SCENARIOS = {
    "easy": [
        {"id": "server-1", "status": "RUNNING", "cpu": 30,  "latency": 50,  "dependencies": []},
        {"id": "server-2", "status": "ERROR",   "cpu": 0,   "latency": 9999,"dependencies": []},
    ],
    "medium": [
        {"id": "server-1", "status": "RUNNING", "cpu": 40,  "latency": 60,  "dependencies": []},
        {"id": "server-2", "status": "ERROR",   "cpu": 0,   "latency": 9999,"dependencies": []},
        {"id": "server-3", "status": "ERROR",   "cpu": 0,   "latency": 9999,"dependencies": ["server-2"]},
    ],
    "hard": [
        {"id": "server-1", "status": "RUNNING", "cpu": 25,  "latency": 55,  "dependencies": []},
        {"id": "server-2", "status": "ERROR",   "cpu": 0,   "latency": 9999,"dependencies": []},
        {"id": "server-3", "status": "ERROR",   "cpu": 0,   "latency": 9999,"dependencies": ["server-2"]},
        {"id": "server-4", "status": "ERROR",   "cpu": 0,   "latency": 9999,"dependencies": ["server-3"]},
    ],
}

MAX_STEPS = 10


class CloudEnv:
    def __init__(self):
        self._servers: List[Dict] = []
        self._step_count: int = 0
        self._task: str = "easy"

    # ------------------------------------------------------------------ #
    # Public OpenEnv API                                                   #
    # ------------------------------------------------------------------ #

    def reset(self, task: str = "easy") -> Dict[str, Any]:
        """Re-initialise environment. Returns OpenEnv-compliant dict."""
        import copy
        self._task = task.lower()
        self._servers = copy.deepcopy(SCENARIOS.get(self._task, SCENARIOS["easy"]))
        self._step_count = 0
        return {
            "observation": {"servers": self._servers},
            "reward": 0.0,
            "done": False,
            "info": {"task": self._task},
        }

    def step(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """Process one action. Returns OpenEnv-compliant dict."""
        self._step_count += 1
        command   = str(action.get("command", "")).upper()
        server_id = str(action.get("server_id", ""))

        reward = 0.0
        info   = {"feedback": "", "correct": False}

        # Rule 5: invalid server id
        server = self._find(server_id)
        if server is None:
            reward = -2.0
            info["feedback"] = f"Server '{server_id}' does not exist."
        elif command != "RESTART":
            reward = -1.0
            info["feedback"] = f"Unknown command '{command}'."
        else:
            reward, info = self._apply_restart(server)

        done = self._is_done()
        if done and self._all_running():
            # Rule 6: completion bonus only if not already added in apply_restart
            if not info.get("_bonus_added"):
                reward += 10.0
                info["feedback"] = (info.get("feedback", "") +
                                    " All servers RUNNING — environment complete.").strip()

        return {
            "observation": {"servers": self._servers},
            "reward": float(reward),
            "done": done,
            "info": info,
        }

    # ------------------------------------------------------------------ #
    # Internal helpers                                                     #
    # ------------------------------------------------------------------ #

    def _find(self, server_id: str):
        for s in self._servers:
            if s["id"] == server_id:
                return s
        return None

    def _blocked_deps(self, server: Dict) -> List[str]:
        """Return list of dependency IDs that are still in ERROR."""
        return [dep for dep in server["dependencies"]
                if self._find(dep) and self._find(dep)["status"] == "ERROR"]

    def _waiting_on(self, server_id: str) -> List[Dict]:
        """Return servers that have server_id as a dependency and are in ERROR."""
        return [s for s in self._servers
                if server_id in s["dependencies"] and s["status"] == "ERROR"]

    def _all_running(self) -> bool:
        return all(s["status"] == "RUNNING" for s in self._servers)

    def _is_done(self) -> bool:
        return self._all_running() or self._step_count >= MAX_STEPS

    def _apply_restart(self, server: Dict):
        reward = 0.0
        info   = {"correct": False, "_bonus_added": False}

        if server["status"] == "RUNNING":
            # Rule 4
            reward = -1.0
            info["feedback"] = f"{server['id']} is already RUNNING; restart penalised."
            return reward, info

        blocked = self._blocked_deps(server)
        if blocked:
            # Rule 3
            reward = -2.0
            info["feedback"] = (f"Cannot restart {server['id']} — dependencies still in ERROR: "
                                f"{', '.join(blocked)}.")
            return reward, info

        # Rule 1: successful restart
        server["status"] = "RUNNING"
        server["cpu"]     = 35
        server["latency"] = 60
        reward += 2.0
        info["correct"] = True

        # Rule 2: bonus for each server that was waiting on this one
        waiting = self._waiting_on(server["id"])
        reward += 3.0 * len(waiting)
        if waiting:
            ids = ", ".join(s["id"] for s in waiting)
            info["feedback"] = (f"Restarted {server['id']}. "
                                f"Unblocked {len(waiting)} dependent(s): {ids}.")
        else:
            info["feedback"] = f"Restarted {server['id']} successfully."

        # Rule 6: all-running bonus (we handle the +10 in step() but flag it here)
        if self._all_running():
            reward += 10.0
            info["_bonus_added"] = True
            info["feedback"] += " All servers now RUNNING."

        return reward, info
