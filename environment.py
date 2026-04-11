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
        info = {"feedback": "", "correct": False, "partial": False, "recommended_next": []}
        
        a_type = action.action_type.lower()
        target = action.target.lower()
        
        a_str = f"{a_type} {target}".strip()

        if self.difficulty == "hard":
            # HARD REQUIRES: diagnose -> scale cpu -> restart service -> clear memory
            if a_type == "diagnose":
                if not self._state.diagnosed:
                    self._state.diagnosed = True
                    reward += 0.2
                    info["feedback"] = "System diagnosed correctly. Logs confirm CPU throttling limits hit, escalating due to an aggressive memory leak."
                    info["correct"] = True
                    info["recommended_next"] = ["scale cpu"]
                else:
                    reward -= 0.1
                    info["feedback"] = "System is already fully diagnosed. Repeating this action wastes critical response time."
                    info["recommended_next"] = ["scale cpu"]
                    
            elif a_type == "scale" and "cpu" in target:
                if not self._state.diagnosed:
                    reward += 0.1
                    info["feedback"] = "Scaling CPU blindly provided temporary relief, but without a diagnosis, the bottleneck is unclear."
                    info["partial"] = True
                    info["recommended_next"] = ["diagnose"]
                elif self._state.cpu > 80:
                    self._state.cpu = 40
                    reward += 0.3
                    self._state.active_incidents -= 1
                    info["feedback"] = "CPU scaled successfully. Hardware load balancing is restored, but the primary service remains unreachable."
                    info["correct"] = True
                    info["recommended_next"] = ["restart service"]
                else:
                    reward -= 0.1
                    info["feedback"] = "Scaling CPU did not help because CPU levels are already optimal. The issue must exist at the service layer."
                    info["recommended_next"] = ["restart service", "clear memory"]
                    
            elif a_type == "restart" and "service" in target:
                if self._state.cpu > 80:
                    reward -= 0.2
                    info["feedback"] = "Service restart failed. Cannot boot service back online while infrastructure CPU overhead is spiking. Fix infrastructure first."
                    info["recommended_next"] = ["scale cpu"]
                elif self._state.service_status in ["down", "slow"]:
                    self._state.service_status = "healthy"
                    reward += 0.3
                    self._state.active_incidents -= 1
                    info["feedback"] = "Service rebooted cleanly and passes health checks. However, background memory leaks may still pose a threat."
                    info["correct"] = True
                    info["recommended_next"] = ["clear memory"]
                else:
                    reward -= 0.1
                    info["feedback"] = "Service is already healthy. Restarting a healthy service drops active user connections unnecessarily."
                    
            elif a_type == "clear" and "memory" in target:
                if self._state.service_status != "healthy":
                    reward += 0.1
                    info["feedback"] = "Memory cleared, removing immediate pressure. But the system is still fundamentally offline. Service restart still required."
                    info["partial"] = True
                    self._state.memory = 30
                    if self._state.active_incidents > 1: self._state.active_incidents -= 1
                    info["recommended_next"] = ["restart service"]
                elif self._state.memory > 80:
                    self._state.memory = 30
                    reward += 0.2
                    self._state.active_incidents = 0
                    info["feedback"] = "Memory successfully cleared. The leak has been patched. System returns to fully operational nominal state."
                    info["correct"] = True
                else:
                    reward -= 0.1
                    info["feedback"] = "Memory layers are already clean. Clearing memory processes did not solve the current active issue."
            else:
                reward -= 0.1
                info["feedback"] = f"Action '{a_str}' was completely ineffective against the system infrastructure."
                info["recommended_next"] = ["diagnose"]

        elif self.difficulty == "medium":
            if a_type == "scale" and "cpu" in target:
                if self._state.cpu > 80:
                    self._state.cpu = 40
                    reward += 0.5
                    self._state.active_incidents -= 1
                    info["feedback"] = "Successfully scaled CPU. The high latency has subsided considerably."
                    info["correct"] = True
                    info["recommended_next"] = ["clear memory"] if self._state.memory > 80 else []
                else:
                    reward -= 0.1
                    info["feedback"] = "CPU is fine. Further scaling is just burning cloud budget unnecessarily."
                    info["recommended_next"] = ["clear memory"]
            elif a_type == "clear" and "memory" in target:
                if self._state.memory > 80:
                    self._state.memory = 30
                    reward += 0.5
                    self._state.active_incidents -= 1
                    info["feedback"] = "Memory caches successfully flushed, resolving memory constraints natively."
                    info["correct"] = True
                    info["recommended_next"] = ["scale cpu"] if self._state.cpu > 80 else []
                else:
                    reward -= 0.1
                    info["feedback"] = "Memory cache is already within acceptable limits. No effect."
                    info["recommended_next"] = ["scale cpu"]
            elif a_type == "restart":
                reward += 0.2
                info["feedback"] = "Service restart forced a temporary connection gap. Latency improved marginally but hardware exhaustion is still present."
                info["partial"] = True
                info["recommended_next"] = ["scale cpu", "clear memory"]
            else:
                reward -= 0.1
                info["feedback"] = f"Ineffective response to resource exhaustion."
                info["recommended_next"] = ["scale cpu"]

        else: # easy
            if a_type == "restart" and "service" in target:
                if self._state.service_status in ["down", "slow"]:
                    self._state.service_status = "healthy"
                    reward += 0.85
                    self._state.active_incidents = 0
                    info["feedback"] = "Excellent. The main API gateway is successfully brought back online."
                    info["correct"] = True
                else:
                    reward -= 0.1
                    info["feedback"] = "Gateway is already online and routing traffic correctly."
            elif a_type == "restart":
                reward += 0.4
                info["feedback"] = "Command executed. Be more specific by declaring the target (e.g. 'restart service') for safer execution."
                info["partial"] = True
                info["recommended_next"] = ["restart service"]
            else:
                reward -= 0.2
                info["feedback"] = f"The action does not target the 502 Bad Gateway failure. Reassess the gateway status."
                info["recommended_next"] = ["restart service"]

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
            feedback=info.get("feedback", "No effect."),
            recommended_next=info.get("recommended_next", [])
        )
        self.history.append(step_res)
        
        return self._state, reward, done, {"step_result": step_res.model_dump()}
