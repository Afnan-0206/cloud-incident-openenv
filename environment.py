from pydantic import BaseModel
from typing import Dict, Any, Tuple, List


class CloudState(BaseModel):
    cpu: int
    memory: int
    service_status: str
    active_incidents: int
    diagnosed: bool = False


class CloudAction(BaseModel):
    action_type: str
    target: str


class StepResult(BaseModel):
    action_str: str
    is_correct: bool
    is_partial: bool
    score_change: float
    feedback: str
    recommended_next: List[str] = []


def _safe(r: float) -> float:
    """Strictly between 0 and 1."""
    if r <= 0.0:
        return 0.15
    if r >= 1.0:
        return 0.85
    return round(max(0.05, min(0.95, r)), 4)


class CloudEnv:
    def __init__(self):
        self._state = CloudState(cpu=50, memory=50, service_status="healthy", active_incidents=0)
        self.history: List[StepResult] = []
        self.difficulty = "easy"
        self.step_count = 0
        self.max_steps = 10
        self.reset()

    def reset(self, difficulty: str = "easy") -> CloudState:
        self.difficulty = difficulty.lower()
        self.step_count = 0
        self.history = []
        if self.difficulty == "easy":
            self._state = CloudState(cpu=60, memory=40, service_status="down", active_incidents=1)
        elif self.difficulty == "medium":
            self._state = CloudState(cpu=95, memory=80, service_status="slow", active_incidents=2)
        else:
            self._state = CloudState(cpu=99, memory=99, service_status="down", active_incidents=3, diagnosed=False)
        return self._state

    def state(self) -> CloudState:
        return self._state

    def parse_action(self, action_str: str) -> CloudAction:
        parts = action_str.lower().strip().split(maxsplit=1)
        if len(parts) == 2:
            return CloudAction(action_type=parts[0], target=parts[1])
        elif len(parts) == 1:
            return CloudAction(action_type=parts[0], target="system")
        return CloudAction(action_type="unknown", target="unknown")

    def step(self, action: CloudAction) -> Tuple[CloudState, float, bool, Dict[str, Any]]:
        self.step_count += 1
        reward = 0.0
        done = False
        info = {"feedback": "", "correct": False, "partial": False, "recommended_next": []}

        a_type = action.action_type.lower()
        target = action.target.lower()
        a_str = f"{a_type} {target}".strip()

        if self.difficulty == "hard":
            if a_type == "diagnose":
                if not self._state.diagnosed:
                    self._state.diagnosed = True
                    reward = 0.2
                    info["feedback"] = "System diagnosed. CPU throttling confirmed with memory leak."
                    info["correct"] = True
                    info["recommended_next"] = ["scale cpu"]
                else:
                    reward = -0.1
                    info["feedback"] = "Already diagnosed."
                    info["recommended_next"] = ["scale cpu"]
            elif a_type == "scale" and "cpu" in target:
                if not self._state.diagnosed:
                    reward = 0.1
                    info["feedback"] = "Scaling CPU without diagnosis provided partial relief."
                    info["partial"] = True
                    info["recommended_next"] = ["diagnose"]
                elif self._state.cpu > 80:
                    self._state.cpu = 40
                    reward = 0.3
                    self._state.active_incidents -= 1
                    info["feedback"] = "CPU scaled. Service still unreachable."
                    info["correct"] = True
                    info["recommended_next"] = ["restart service"]
                else:
                    reward = -0.1
                    info["feedback"] = "CPU already optimal."
                    info["recommended_next"] = ["restart service"]
            elif a_type == "restart" and "service" in target:
                if self._state.cpu > 80:
                    reward = -0.2
                    info["feedback"] = "Cannot restart while CPU is spiking."
                    info["recommended_next"] = ["scale cpu"]
                elif self._state.service_status in ["down", "slow"]:
                    self._state.service_status = "healthy"
                    reward = 0.3
                    self._state.active_incidents -= 1
                    info["feedback"] = "Service rebooted. Memory leak may persist."
                    info["correct"] = True
                    info["recommended_next"] = ["clear memory"]
                else:
                    reward = -0.1
                    info["feedback"] = "Service already healthy."
            elif a_type == "clear" and "memory" in target:
                if self._state.service_status != "healthy":
                    reward = 0.1
                    info["feedback"] = "Memory cleared but service still offline."
                    info["partial"] = True
                    self._state.memory = 30
                    if self._state.active_incidents > 1:
                        self._state.active_incidents -= 1
                    info["recommended_next"] = ["restart service"]
                elif self._state.memory > 80:
                    self._state.memory = 30
                    reward = 0.2
                    self._state.active_incidents = 0
                    info["feedback"] = "Memory cleared. System fully operational."
                    info["correct"] = True
                else:
                    reward = -0.1
                    info["feedback"] = "Memory already clean."
            else:
                reward = -0.1
                info["feedback"] = f"Action '{a_str}' ineffective."
                info["recommended_next"] = ["diagnose"]

        elif self.difficulty == "medium":
            if a_type == "scale" and "cpu" in target:
                if self._state.cpu > 80:
                    self._state.cpu = 40
                    reward = 0.5
                    self._state.active_incidents -= 1
                    info["feedback"] = "CPU scaled. Latency subsided."
                    info["correct"] = True
                    info["recommended_next"] = ["clear memory"] if self._state.memory > 80 else []
                else:
                    reward = -0.1
                    info["feedback"] = "CPU already fine."
                    info["recommended_next"] = ["clear memory"]
            elif a_type == "clear" and "memory" in target:
                if self._state.memory > 80:
                    self._state.memory = 30
                    reward = 0.5
                    self._state.active_incidents -= 1
                    info["feedback"] = "Memory flushed."
                    info["correct"] = True
                    info["recommended_next"] = ["scale cpu"] if self._state.cpu > 80 else []
                else:
                    reward = -0.1
                    info["feedback"] = "Memory already fine."
                    info["recommended_next"] = ["scale cpu"]
            elif a_type == "restart":
                reward = 0.2
                info["feedback"] = "Restart helped marginally."
                info["partial"] = True
                info["recommended_next"] = ["scale cpu", "clear memory"]
            else:
                reward = -0.1
                info["feedback"] = "Ineffective action."
                info["recommended_next"] = ["scale cpu"]

        else:  # easy
            if a_type == "restart" and "service" in target:
                if self._state.service_status in ["down", "slow"]:
                    self._state.service_status = "healthy"
                    reward = 0.85  # was 1.0 — now safe
                    self._state.active_incidents = 0
                    info["feedback"] = "API gateway back online."
                    info["correct"] = True
                else:
                    reward = -0.1
                    info["feedback"] = "Gateway already online."
            elif a_type == "restart":
                reward = 0.4
                info["feedback"] = "Specify target: 'restart service'."
                info["partial"] = True
                info["recommended_next"] = ["restart service"]
            else:
                reward = -0.1
                info["feedback"] = "Action does not target the 502 failure."
                info["recommended_next"] = ["restart service"]

        if self._state.service_status == "healthy" and self._state.cpu <= 70 and self._state.memory <= 70 and self._state.active_incidents == 0:
            done = True
        if self.step_count >= self.max_steps:
            done = True

        # Apply safe reward
        safe_r = _safe(reward)

        step_res = StepResult(
            action_str=a_str,
            is_correct=info.get("correct", False),
            is_partial=info.get("partial", False),
            score_change=safe_r,
            feedback=info.get("feedback", "No effect."),
            recommended_next=info.get("recommended_next", [])
        )
        self.history.append(step_res)

        return self._state, safe_r, done, {"step_result": step_res.model_dump()}