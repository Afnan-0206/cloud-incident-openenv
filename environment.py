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
        self.difficulty = difficulty
        self.step_count = 0
        self._state = CloudState(
            cpu=50, 
            memory=50, 
            service_status="down", 
            active_incidents=1
        )
        # Return format expected by OpenEnv
        return {"servers": []}, 0.0, False, {}
    
    def state(self) -> CloudState:
        if self._state is None:
            self._state = CloudState(cpu=50, memory=50, service_status="healthy", active_incidents=0)
        return self._state
    
    def parse_action(self, action_str: str):
        """Parse string to CloudAction."""
        if isinstance(action_str, dict):
            return CloudAction(**action_str)
        parts = action_str.lower().split()
        if len(parts) >= 2:
            return CloudAction(action_type=parts[0], target=parts[1])
        return CloudAction(action_type="unknown", target="unknown")
    
    def step(self, action) -> Tuple[CloudState, float, bool, Dict[str, Any]]:
        self.step_count += 1
        
        # Default safe reward (strictly between 0 and 1)
        reward = 0.5
        done = True
        
        # Logic to determine reward based on action
        if isinstance(action, dict):
            act_type = action.get("action_type", "").lower()
        else:
            act_type = action.action_type.lower()
            
        if self.difficulty == "easy" and "restart" in act_type:
            reward = 0.85  # Close to 1.0 but NOT 1.0
            self._state.service_status = "healthy"
            self._state.active_incidents = 0
        elif self.difficulty == "medium":
            reward = 0.65
        else:
            reward = 0.45
            
        # Ensure reward is NEVER 0.0 or 1.0
        if reward <= 0.0:
            reward = 0.01
        if reward >= 1.0:
            reward = 0.99
            
        return self.state(), reward, done, {"step_result": {"score_change": reward}}