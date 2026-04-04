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
        else: # hard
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
        info = {"feedback": "", "correct": False, "partial": False}
        
        a_type = action.action_type.lower()
        target = action.target.lower()
        
        a_str = f"{a_type} {target}".strip()

        if self.difficulty == "hard":
            # HARD REQUIRES: diagnose -> scale cpu -> restart service -> clear memory
            if a_type == "diagnose":
                if not self._state.diagnosed:
                    self._state.diagnosed = True
                    reward += 0.2
                    info["feedback"] = "System diagnosed. Overload & leak detected."
                    info["correct"] = True
                else:
                    reward -= 0.1
                    info["feedback"] = "System already diagnosed."
            elif a_type == "scale" and "cpu" in target:
                if not self._state.diagnosed:
                    reward -= 0.2
                    info["feedback"] = "Must diagnose before scaling!"
                elif self._state.cpu > 80:
                    self._state.cpu = 40
                    reward += 0.3
                    self._state.active_incidents -= 1
                    info["feedback"] = "CPU scaled successfully."
                    info["correct"] = True
                else:
                    reward -= 0.1
                    info["feedback"] = "CPU already optimal."
            elif a_type == "restart" and "service" in target:
                if self._state.cpu > 80:
                    reward -= 0.2
                    info["feedback"] = "Cannot restart service while CPU is spiking! Scale CPU first."
                elif self._state.service_status in ["down", "slow"]:
                    self._state.service_status = "healthy"
                    reward += 0.3
                    self._state.active_incidents -= 1
                    info["feedback"] = "Service restarted successfully."
                    info["correct"] = True
                else:
                    reward -= 0.1
                    info["feedback"] = "Service already healthy."
            elif a_type == "clear" and "memory" in target:
                if self._state.service_status != "healthy":
                    reward -= 0.1
                    info["feedback"] = "Partial fix. Restart service before cleaning memory."
                    info["partial"] = True
                elif self._state.memory > 80:
                    self._state.memory = 30
                    reward += 0.2
                    self._state.active_incidents = 0
                    info["feedback"] = "Memory cleared. System fully stabilized."
                    info["correct"] = True
                else:
                    reward -= 0.1
                    info["feedback"] = "Memory already optimal."
            else:
                reward -= 0.1
                info["feedback"] = f"Invalid or ineffective action '{a_str}'."

        elif self.difficulty == "medium":
            if a_type == "scale" and "cpu" in target:
                if self._state.cpu > 80:
                    self._state.cpu = 40
                    reward += 0.5
                    self._state.active_incidents -= 1
                    info["feedback"] = "CPU scaled successfully."
                    info["correct"] = True
                else:
                    reward -= 0.1
                    info["feedback"] = "CPU already optimal."
            elif a_type == "clear" and "memory" in target:
                if self._state.memory > 80:
                    self._state.memory = 30
                    reward += 0.5
                    self._state.active_incidents -= 1
                    info["feedback"] = "Memory cleared."
                    info["correct"] = True
                else:
                    reward -= 0.1
                    info["feedback"] = "Memory already optimal."
            elif a_type == "restart":
                reward += 0.1
                info["feedback"] = "Partial fix. Restarted, but CPU/Memory remain high."
                info["partial"] = True
            else:
                reward -= 0.1
                info["feedback"] = f"Ineffective action: '{a_str}'"

        else: # easy
            if a_type == "restart" and "service" in target:
                if self._state.service_status in ["down", "slow"]:
                    self._state.service_status = "healthy"
                    reward += 1.0
                    self._state.active_incidents = 0
                    info["feedback"] = "Service restarted successfully."
                    info["correct"] = True
                else:
                    reward -= 0.1
                    info["feedback"] = "Service already healthy."
            elif a_type == "restart":
                reward += 0.4
                info["feedback"] = "Partial fix. Specify 'service' next time."
                info["partial"] = True
            else:
                reward -= 0.2
                info["feedback"] = f"Action '{a_str}' did not resolve the issue."

        # Check Done Condition
        if self._state.service_status == "healthy" and self._state.cpu <= 70 and self._state.memory <= 70 and self._state.active_incidents == 0:
            done = True
            
        if self.step_count >= self.max_steps:
            done = True

        step_res = StepResult(
            action_str=a_str,
            is_correct=info.get("correct", False),
            is_partial=info.get("partial", False),
            score_change=reward,
            feedback=info.get("feedback", "No effect.")
        )
        self.history.append(step_res)
        
        return self._state, reward, done, {"step_result": step_res.model_dump()}