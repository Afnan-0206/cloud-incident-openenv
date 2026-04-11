from pydantic import BaseModel
from typing import Dict, Any, Tuple, List, Optional
import json

class CloudState(BaseModel):
    """Current state of the cloud environment."""
    cpu: int
    memory: int
    service_status: str
    active_incidents: int
    diagnosed: bool = False

class CloudAction(BaseModel):
    """Action to take in the environment."""
    action_type: str
    target: str

class StepResult(BaseModel):
    """Result of a step."""
    action_str: str
    is_correct: bool
    is_partial: bool
    score_change: float
    feedback: str
    recommended_next: List[str] = []

class Server(BaseModel):
    """Server representation for the environment."""
    id: str
    status: str  # "RUNNING" or "ERROR"
    cpu: int
    latency: int
    dependencies: List[str]

class Observation(BaseModel):
    """Observation containing list of servers."""
    servers: List[Server]

class CloudEnv:
    """Cloud Operations Environment with server-based architecture."""
    
    def __init__(self):
        self.servers: Dict[str, Server] = {}
        self.difficulty = "easy"
        self.step_count = 0
        self.max_steps = 10
        self._state: Optional[CloudState] = None
        
    def reset(self, difficulty: str = "easy") -> Tuple[Dict[str, Any], float, bool, Dict[str, Any]]:
        """Reset environment to initial state based on difficulty."""
        self.difficulty = difficulty.lower()
        self.step_count = 0
        self.servers = {}
        
        if self.difficulty == "easy":
            # 2 servers: server-1 (RUNNING), server-2 (ERROR, no deps)
            self.servers = {
                "server-1": Server(id="server-1", status="RUNNING", cpu=50, latency=20, dependencies=[]),
                "server-2": Server(id="server-2", status="ERROR", cpu=80, latency=100, dependencies=[])
            }
        elif self.difficulty == "medium":
            # 3 servers: server-1 (RUNNING), server-2 (ERROR), server-3 (ERROR, depends on server-2)
            self.servers = {
                "server-1": Server(id="server-1", status="RUNNING", cpu=50, latency=20, dependencies=[]),
                "server-2": Server(id="server-2", status="ERROR", cpu=90, latency=150, dependencies=[]),
                "server-3": Server(id="server-3", status="ERROR", cpu=85, latency=120, dependencies=["server-2"])
            }
        elif self.difficulty == "hard":
            # 4 servers in a chain: server-1 (RUNNING), server-2 (ERROR), server-3 (ERROR, depends on 2), server-4 (ERROR, depends on 3)
            self.servers = {
                "server-1": Server(id="server-1", status="RUNNING", cpu=50, latency=20, dependencies=[]),
                "server-2": Server(id="server-2", status="ERROR", cpu=95, latency=200, dependencies=[]),
                "server-3": Server(id="server-3", status="ERROR", cpu=90, latency=180, dependencies=["server-2"]),
                "server-4": Server(id="server-4", status="ERROR", cpu=88, latency=160, dependencies=["server-3"])
            }
        
        # Create legacy state for backwards compatibility
        self._state = CloudState(
            cpu=50,
            memory=50,
            service_status="healthy" if all(s.status == "RUNNING" for s in self.servers.values()) else "down",
            active_incidents=sum(1 for s in self.servers.values() if s.status == "ERROR"),
            diagnosed=False
        )
        
        observation = {"servers": [s.model_dump() for s in self.servers.values()]}
        return observation, 0.0, False, {}
    
    def state(self) -> CloudState:
        """Return current state (legacy compatibility)."""
        if self._state is None:
            self._state = CloudState(cpu=50, memory=50, service_status="healthy", active_incidents=0)
        # Update state based on servers
        error_count = sum(1 for s in self.servers.values() if s.status == "ERROR")
        self._state.active_incidents = error_count
        self._state.service_status = "healthy" if error_count == 0 else "down"
        return self._state
    
    def parse_action(self, action_str: str) -> Dict[str, str]:
        """Parse string action into command dict or return dict as-is."""
        if isinstance(action_str, dict):
            return action_str
        
        # Try to parse JSON if it's a JSON string
        try:
            parsed = json.loads(action_str)
            if isinstance(parsed, dict):
                return parsed
        except:
            pass
        
        # Parse natural language: "restart service" -> {"command": "RESTART", "server_id": "server-1"}
        parts = action_str.lower().strip().split()
        if len(parts) >= 2:
            if "restart" in parts[0]:
                # Find first ERROR server or default to server-2
                target = "server-2"
                for sid, srv in self.servers.items():
                    if srv.status == "ERROR":
                        target = sid
                        break
                return {"command": "RESTART", "server_id": target}
            elif "scale" in parts[0]:
                return {"command": "SCALE", "server_id": "server-1"}
            elif "diagnose" in parts[0]:
                return {"command": "DIAGNOSE", "server_id": "server-1"}
        
        # Default fallback
        return {"command": "RESTART", "server_id": "server-2"}
    
    def step(self, action: Any) -> Tuple[CloudState, float, bool, Dict[str, Any]]:
        """Execute one step."""
        self.step_count += 1
        reward = 0.0
        done = False
        info = {"step_result": {}}
        
        # Handle different action formats
        if isinstance(action, CloudAction):
            # Convert CloudAction to dict format
            command = action.action_type.upper()
            # Map action type to server_id (simple heuristic)
            if action.target.startswith("server-"):
                server_id = action.target
            else:
                server_id = "server-2"  # Default target
            action_dict = {"command": command, "server_id": server_id}
        elif isinstance(action, dict):
            action_dict = action
        else:
            action_dict = self.parse_action(str(action))
        
        command = action_dict.get("command", "").upper()
        server_id = action_dict.get("server_id", action_dict.get("target", "unknown"))
        
        # Rule 5: Invalid server_id -> -2.0
        if server_id not in self.servers:
            reward = -2.0
            info["step_result"] = {
                "action_str": f"{command} {server_id}",
                "is_correct": False,
                "is_partial": False,
                "score_change": reward,
                "feedback": "Invalid server ID",
                "recommended_next": []
            }
            return self.state(), reward, False, info
        
        server = self.servers[server_id]
        
        # Rule 4: Restart healthy (RUNNING) server -> -1.0
        if command == "RESTART" and server.status == "RUNNING":
            reward = -1.0
            info["step_result"] = {
                "action_str": f"{command} {server_id}",
                "is_correct": False,
                "is_partial": False,
                "score_change": reward,
                "feedback": "Cannot restart healthy server",
                "recommended_next": []
            }
            return self.state(), reward, False, info
        
        # Rule 3: Restart before dependency fixed -> -2.0
        if command == "RESTART" and server.status == "ERROR":
            for dep_id in server.dependencies:
                if dep_id in self.servers and self.servers[dep_id].status == "ERROR":
                    reward = -2.0
                    info["step_result"] = {
                        "action_str": f"{command} {server_id}",
                        "is_correct": False,
                        "is_partial": False,
                        "score_change": reward,
                        "feedback": "Dependency not fixed",
                        "recommended_next": [f"restart {dep_id}"]
                    }
                    return self.state(), reward, False, info
        
        # Rule 1: Correct restart of ERROR server -> +2.0
        if command == "RESTART" and server.status == "ERROR":
            server.status = "RUNNING"
            server.cpu = 50  # Reset CPU
            server.latency = 20  # Reset latency
            reward = 2.0
            
            # Rule 2: Bonus +3.0 if this unblocks waiting dependents
            dependents = [s for s in self.servers.values() if server_id in s.dependencies and s.status == "ERROR"]
            if dependents:
                reward += 3.0
            
            info["step_result"] = {
                "action_str": f"{command} {server_id}",
                "is_correct": True,
                "is_partial": False,
                "score_change": reward,
                "feedback": f"Server {server_id} restarted successfully",
                "recommended_next": []
            }
            
            # Check if all servers are running
            all_running = all(s.status == "RUNNING" for s in self.servers.values())
            if all_running:
                # Rule 6: All RUNNING -> +10 bonus and done=True
                reward += 10.0
                done = True
                info["step_result"]["score_change"] = reward
                info["step_result"]["feedback"] += " All systems operational!"
            
            return self.state(), reward, done, info
        
        # Rule 7: Max steps reached
        if self.step_count >= self.max_steps:
            done = True
        
        # Default case: unknown action
        if reward == 0.0:
            reward = -0.1
            info["step_result"] = {
                "action_str": f"{command} {server_id}",
                "is_correct": False,
                "is_partial": False,
                "score_change": reward,
                "feedback": "Unknown or ineffective action",
                "recommended_next": []
            }
        
        return self.state(), reward, done, info