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
    return round(max(0.01, min(0.99, float(r))), 4)

class CloudEnv:
    def __init__(self):
        self._state = None
        self.history: List[StepResult] = []
        self.difficulty = "easy"
        self.step_count = 0
        self.max_steps = 10
        self.reset()

    def reset(self, difficulty: str = "easy") -> Dict[str, Any]:
        self.difficulty = difficulty.lower()
        self.step_count = 0
        self.history = []
        
        if self.difficulty == "easy":
            self._state = CloudState(cpu=60, memory=40, service_status="down", active_incidents=1)
        elif self.difficulty == "medium":
            self._state = CloudState(cpu=95, memory=80, service_status="slow", active_incidents=2)
        else:
            self._state = CloudState(cpu=99, memory=99, service_status="down", active_incidents=3, diagnosed=False)
        
        return {
            "observation": {"servers": [self._state.model_dump()], "status": self._state.service_status},
            "reward": _safe(0.0),  # 🔥 FIXED
            "done": False,
            "info": {"msg": f"Environment reset to {self.difficulty}"}
        }

    def state(self) -> CloudState:
        return self._state

    def parse_action(self, action_str: Any) -> CloudAction:
        parts = str(action_str).lower().strip().split(maxsplit=1)
        if len(parts) == 2:
            return CloudAction(action_type=parts[0], target=parts[1])
        elif len(parts) == 1:
            return CloudAction(action_type=parts[0], target="system")
        return CloudAction(action_type="unknown", target="unknown")

    def step(self, action_input: Any) -> Tuple[CloudState, float, bool, Dict[str, Any]]:
        self.step_count += 1
        action = self.parse_action(action_input)
        
        reward = 0.15
        done = False
        info = {"feedback": "Action ineffective.", "correct": False, "partial": False, "recommended_next": []}

        a_type = action.action_type
        target = action.target

        if self.difficulty == "hard":
            if a_type == "diagnose":
                if not self._state.diagnosed:
                    self._state.diagnosed = True
                    reward = 0.25
                    info.update({"feedback": "Diagnosed.", "correct": True})
            elif a_type == "scale" and "cpu" in target:
                if self._state.diagnosed:
                    self._state.cpu = 40
                    reward = 0.35
            elif a_type == "restart" and "service" in target:
                if self._state.cpu <= 70:
                    self._state.service_status = "healthy"
                    reward = 0.35
            elif a_type == "clear" and "memory" in target:
                if self._state.service_status == "healthy":
                    self._state.memory = 30
                    self._state.active_incidents = 0
                    reward = 0.45

        elif self.difficulty == "medium":
            if a_type == "scale" and "cpu" in target:
                self._state.cpu = 40
                reward = 0.45
            elif a_type == "clear" and "memory" in target:
                self._state.memory = 30
                reward = 0.45
            elif a_type == "restart":
                reward = 0.25

        else:
            if a_type == "restart" and "service" in target:
                self._state.service_status = "healthy"
                self._state.active_incidents = 0
                reward = 0.95

        if self._state.service_status == "healthy" and self._state.active_incidents == 0:
            done = True

        if self.step_count >= self.max_steps:
            done = True

        safe_r = _safe(reward)

        step_res = StepResult(
            action_str=f"{a_type} {target}",
            is_correct=info["correct"],
            is_partial=info["partial"],
            score_change=safe_r,
            feedback=info["feedback"],
            recommended_next=info["recommended_next"]
        )

        self.history.append(step_res)

        return self._state, safe_r, done, {"step_result": step_res.model_dump()}