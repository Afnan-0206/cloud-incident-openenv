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

class CloudEnv:
    def __init__(self):
        self._state = None
        self.difficulty = "easy"
        self.step_count = 0
        self.max_steps = 10
        
    def reset(self, difficulty: str = "easy"):
        self.difficulty = difficulty.lower()
        self.step_count = 0
        
        if self.difficulty == "easy":
            self._state = CloudState(
                cpu=60, memory=40, service_status="down", 
                active_incidents=1, diagnosed=False
            )
        elif self.difficulty == "medium":
            self._state = CloudState(
                cpu=95, memory=80, service_status="slow", 
                active_incidents=2, diagnosed=False
            )
        else:  # hard
            self._state = CloudState(
                cpu=99, memory=99, service_status="down", 
                active_incidents=3, diagnosed=False
            )
        
        # Return format expected by OpenEnv
        return {
            "observation": {"servers": []},
            "reward": 0.0,
            "done": False,
            "info": {}
        }
    
    def state(self) -> CloudState:
        if self._state is None:
            self._state = CloudState(cpu=50, memory=50, service_status="healthy", active_incidents=0)
        return self._state
    
    def parse_action(self, action_str: str):
        """Parse string to CloudAction."""
        if isinstance(action_str, dict):
            if "action_type" in action_str:
                return CloudAction(**action_str)
            # Handle alternative format
            cmd = action_str.get("command", "").lower()
            target = action_str.get("server_id", action_str.get("target", "service"))
            return CloudAction(action_type=cmd, target=target)
        
        parts = action_str.lower().strip().split(maxsplit=1)
        if len(parts) == 2:
            return CloudAction(action_type=parts[0], target=parts[1])
        elif len(parts) == 1:
            return CloudAction(action_type=parts[0], target="system")
        return CloudAction(action_type="unknown", target="unknown")
    
    def step(self, action) -> Tuple[CloudState, float, bool, Dict[str, Any]]:
        self.step_count += 1
        
        # Parse action
        if isinstance(action, CloudAction):
            a_type = action.action_type.lower()
        elif isinstance(action, dict):
            a_type = action.get("action_type", action.get("command", "")).lower()
        else:
            a_type = str(action).lower()
        
        reward = 0.5  # Default middle value
        done = False
        
        # Logic per difficulty
        if self.difficulty == "hard":
            if "diagnose" in a_type:
                if not self._state.diagnosed:
                    self._state.diagnosed = True
                    reward = 0.65
                else:
                    reward = 0.45
            elif "scale" in a_type:
                if self._state.cpu > 80:
                    self._state.cpu = 40
                    reward = 0.75
                else:
                    reward = 0.45
            elif "restart" in a_type:
                if self._state.service_status in ["down", "slow"]:
                    self._state.service_status = "healthy"
                    reward = 0.85
                    self._state.active_incidents = max(0, self._state.active_incidents - 1)
                else:
                    reward = 0.35
            elif "clear" in a_type:
                if self._state.memory > 80:
                    self._state.memory = 30
                    reward = 0.55
                    self._state.active_incidents = 0
                    done = True
                else:
                    reward = 0.45
            else:
                reward = 0.25
        
        elif self.difficulty == "medium":
            if "scale" in a_type and self._state.cpu > 80:
                self._state.cpu = 40
                reward = 0.75
                self._state.active_incidents = max(0, self._state.active_incidents - 1)
            elif "clear" in a_type and self._state.memory > 80:
                self._state.memory = 30
                reward = 0.75
                self._state.active_incidents = max(0, self._state.active_incidents - 1)
            elif "restart" in a_type:
                reward = 0.55
            else:
                reward = 0.35
            
            if self._state.active_incidents == 0:
                done = True
        
        else:  # easy
            if "restart" in a_type:
                if self._state.service_status in ["down", "slow"]:
                    self._state.service_status = "healthy"
                    reward = 0.85  # High but NOT 1.0
                    self._state.active_incidents = 0
                    done = True
                else:
                    reward = 0.35
            else:
                reward = 0.25
        
        # Max steps
        if self.step_count >= self.max_steps:
            done = True
        
        # CRITICAL: Ensure reward is strictly 0-1, never 0.0 or 1.0
        if reward <= 0.0:
            reward = 0.01
        if reward >= 1.0:
            reward = 0.99
        
        return self._state, reward, done, {"step_result": {"score_change": reward}}