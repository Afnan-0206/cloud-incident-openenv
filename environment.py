"""Deterministic, shared transition engine for local and HTTP simulations."""
from math import isfinite
from typing import Any, Dict, List, Tuple
from pydantic import BaseModel, Field

RECOVERY_ACTIONS = {
    "easy": ("restart service",),
    "medium": ("scale cpu", "clear memory"),
    "hard": ("diagnose system", "scale cpu", "restart service", "clear memory"),
}
INITIAL = {
    "easy": (60, 40, "down", 1),
    "medium": (95, 80, "slow", 2),
    "hard": (99, 99, "down", 3),
}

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
    is_partial: bool = False
    score_change: float
    feedback: str
    recommended_next: List[str] = Field(default_factory=list)

def _safe(reward: float) -> float:
    value = float(reward)
    return round(max(0.01, min(0.99, value)), 4) if isfinite(value) else 0.01

class CloudEnv:
    def __init__(self):
        self.max_steps = 10
        self.reset()

    def reset(self, difficulty: str = "easy") -> Dict[str, Any]:
        difficulty = str(difficulty).lower()
        if difficulty not in INITIAL:
            raise ValueError("difficulty must be easy, medium, or hard")
        self.difficulty = difficulty
        self.step_count = 0
        self.history: List[StepResult] = []
        self.done = False
        cpu, memory, service, active = INITIAL[difficulty]
        self._state = CloudState(cpu=cpu, memory=memory, service_status=service, active_incidents=active)
        return {
            "observation": {"servers": [self.state().model_dump()], "status": service},
            "reward": _safe(0), "done": False,
            "info": {"msg": f"Environment reset to {difficulty}"},
        }

    def state(self) -> CloudState:
        return self._state.model_copy()

    @property
    def resolved(self) -> bool:
        s = self._state
        return s.service_status == "healthy" and s.cpu <= 70 and s.memory <= 70 and s.active_incidents == 0

    def parse_action(self, action_input: Any) -> CloudAction:
        if isinstance(action_input, CloudAction):
            action_input = f"{action_input.action_type} {action_input.target}"
        elif isinstance(action_input, dict):
            action_input = f"{action_input.get('action_type', '')} {action_input.get('target', '')}"
        parts = str(action_input).lower().strip().split(maxsplit=1)
        return CloudAction(action_type=parts[0] if parts else "unknown", target=parts[1] if len(parts) == 2 else "system")

    def next_actions(self) -> List[str]:
        return [a for a in RECOVERY_ACTIONS[self.difficulty]
                if not any(step.action_str == a and step.is_correct for step in self.history)]

    def step(self, action_input: Any) -> Tuple[CloudState, float, bool, Dict[str, Any]]:
        action = self.parse_action(action_input)
        label = f"{action.action_type} {action.target}"
        if self.done:
            result = StepResult(action_str=label, is_correct=False, score_change=0.01,
                                feedback="Episode terminated; reset before another step.")
            return self.state(), result.score_change, True, {"step_result": result.model_dump()}
        self.step_count += 1
        s = self._state
        correct = False
        if self.difficulty == "easy":
            if label == "restart service" and s.service_status != "healthy":
                s.service_status = "healthy"
                s.active_incidents = 0
                correct = True
        elif self.difficulty == "medium":
            if label == "scale cpu" and s.cpu > 70:
                s.cpu = 40
                correct = True
            elif label == "clear memory" and s.memory > 70:
                s.memory = 30
                correct = True
            s.active_incidents = int(s.cpu > 70) + int(s.memory > 70)
            if s.active_incidents == 0:
                s.service_status = "healthy"
        else:
            if label == "diagnose system" and not s.diagnosed:
                s.diagnosed = True
                correct = True
            elif label == "scale cpu" and s.diagnosed and s.cpu > 70:
                s.cpu = 40
                correct = True
            elif label == "restart service" and s.cpu <= 70 and s.service_status != "healthy":
                s.service_status = "healthy"
                correct = True
            elif label == "clear memory" and s.service_status == "healthy" and s.memory > 70:
                s.memory = 30
                correct = True
            s.active_incidents = int(s.cpu > 70) + int(s.memory > 70) + int(s.service_status != "healthy")
        self.done = self.resolved or self.step_count >= self.max_steps
        reward = _safe(0.95 if self.resolved else 0.65 if correct else 0.05)
        result = StepResult(action_str=label, is_correct=correct, score_change=reward,
                            feedback="Recovery action applied." if correct else "Action ineffective or out of sequence.")
        self.history.append(result)
        result.recommended_next = [] if self.done else self.next_actions()[:1]
        return self.state(), reward, self.done, {"step_result": result.model_dump()}
