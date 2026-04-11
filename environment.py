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
    """Strictly bounds rewards to (0, 1) range for OpenEnv compliance."""
    return round(max(0.01, min(0.99, r)), 4)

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
        else:  # hard
            self._state = CloudState(cpu=99, memory=99, service_status="down", active_incidents=3, diagnosed=False)
        
        return {
            "observation": {"servers": [self._state.model_dump()], "status": self._state.service_status},
            "reward": 0.0,
            "done": False,
            "info": {"msg": f"Environment reset to {self.difficulty}"}
        }

    def state(self) -> CloudState:
        if self._state is None:
            self._state = CloudState(cpu=50, memory=50, service_status="healthy", active_incidents=0)
        return self._state

    def parse_action(self, action_str: Any) -> CloudAction:
        """Standardizes input from strings or dicts into CloudAction objects."""
        if isinstance(action_str, dict):
            a_type = action_str.get("action_type", action_str.get("command", "unknown")).lower()
            target = action_str.get("target", action_str.get("server_id", "system")).lower()
            return CloudAction(action_type=a_type, target=target)
        
        parts = str(action_str).lower().strip().split(maxsplit=1)
        if len(parts) == 2:
            return CloudAction(action_type=parts[0], target=parts[1])
        elif len(parts) == 1:
            return CloudAction(action_type=parts[0], target="system")
        return CloudAction(action_type="unknown", target="unknown")

    def step(self, action_input: Any) -> Tuple[CloudState, float, bool, Dict[str, Any]]:
        self.step_count += 1
        action = self.parse_action(action_input)
        
        reward = 0.15  # Default baseline penalty for ineffective actions
        done = False
        info = {"feedback": "Action ineffective.", "correct": False, "partial": False, "recommended_next": []}

        a_type = action.action_type
        target = action.target

        # --- HARD DIFFICULTY LOGIC (Sequential Dependency) ---
        if self.difficulty == "hard":
            if a_type == "diagnose":
                if not self._state.diagnosed:
                    self._state.diagnosed = True
                    reward = 0.25
                    info.update({"feedback": "System diagnosed. CPU throttling confirmed.", "correct": True, "recommended_next": ["scale cpu"]})
                else:
                    reward = 0.15
                    info["feedback"] = "Already diagnosed."
            
            elif a_type == "scale" and "cpu" in target:
                if self._state.diagnosed and self._state.cpu > 80:
                    self._state.cpu = 40
                    reward = 0.35
                    self._state.active_incidents = max(0, self._state.active_incidents - 1)
                    info.update({"feedback": "CPU scaled successfully.", "correct": True, "recommended_next": ["restart service"]})
                else:
                    reward = 0.10
                    info["feedback"] = "Diagnosis required first or CPU already optimal."
            
            elif a_type == "restart" and "service" in target:
                if self._state.cpu <= 70 and self._state.service_status in ["down", "slow"]:
                    self._state.service_status = "healthy"
                    reward = 0.35
                    self._state.active_incidents = max(0, self._state.active_incidents - 1)
                    info.update({"feedback": "Service rebooted.", "correct": True, "recommended_next": ["clear memory"]})
                else:
                    reward = 0.10
                    info["feedback"] = "Fix CPU bottleneck before restarting."

            elif a_type == "clear" and "memory" in target:
                if self._state.service_status == "healthy" and self._state.memory > 80:
                    self._state.memory = 30
                    reward = 0.45
                    self._state.active_incidents = 0
                    info.update({"feedback": "Memory cleared. System fully operational.", "correct": True})
                else:
                    reward = 0.10
                    info["feedback"] = "Restore service health before clearing memory."

        # --- MEDIUM DIFFICULTY LOGIC ---
        elif self.difficulty == "medium":
            if a_type == "scale" and "cpu" in target:
                self._state.cpu = 40
                reward = 0.45
                self._state.active_incidents = max(0, self._state.active_incidents - 1)
                info.update({"feedback": "CPU capacity increased.", "correct": True})
            elif a_type == "clear" and "memory" in target:
                self._state.memory = 30
                reward = 0.45
                self._state.active_incidents = max(0, self._state.active_incidents - 1)
                info.update({"feedback": "Memory cache flushed.", "correct": True})
            elif a_type == "restart":
                reward = 0.25
                info.update({"feedback": "Restart helped marginally.", "partial": True, "recommended_next": ["scale cpu", "clear memory"]})

        # --- EASY DIFFICULTY LOGIC ---
        else:
            if a_type == "restart" and "service" in target:
                self._state.service_status = "healthy"
                self._state.active_incidents = 0
                reward = 0.95
                info.update({"feedback": "API gateway back online.", "correct": True})
            elif a_type == "restart":
                reward = 0.40
                info.update({"feedback": "Specify target: 'restart service'.", "partial": True})

        # --- TERMINATION CHECK ---
        if (self._state.service_status == "healthy" and 
            self._state.active_incidents == 0 and 
            self._state.cpu < 80 and 
            self._state.memory < 80):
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