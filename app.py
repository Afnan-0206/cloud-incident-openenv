from fastapi import FastAPI, Body, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os
import uuid
import hashlib
import traceback
from datetime import datetime
from typing import Dict, Any, Optional, List

app = FastAPI(title="CloudOps Training Simulator - OpenEnv Ready")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
current_state = {}
responses_log = []

# Static files
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# =============================================================================
# CRITICAL: SAFE REWARD FUNCTION
# =============================================================================

def safe_reward(reward: float) -> float:
    """Strictly (0,1) range, never 0.0 or 1.0."""
    if reward is None:
        return 0.5
    try:
        val = float(reward)
        if val <= 0.0:
            return 0.01
        if val >= 1.0:
            return 0.99
        return round(max(0.01, min(0.99, val)), 4)
    except:
        return 0.5

# =============================================================================
# BULLETPROOF ENVIRONMENT CLASS
# =============================================================================

class SimpleEnv:
    def __init__(self):
        self.difficulty = "easy"
        self.servers = []
        self.step_count = 0
        
    def reset(self, difficulty: str = "easy"):
        self.difficulty = difficulty
        self.step_count = 0
        
        if difficulty == "easy":
            self.servers = [
                {"id": "server-1", "status": "RUNNING", "cpu": 50, "latency": 20, "dependencies": []},
                {"id": "server-2", "status": "ERROR", "cpu": 80, "latency": 100, "dependencies": []}
            ]
        elif difficulty == "medium":
            self.servers = [
                {"id": "server-1", "status": "RUNNING", "cpu": 50, "latency": 20, "dependencies": []},
                {"id": "server-2", "status": "ERROR", "cpu": 90, "latency": 150, "dependencies": []},
                {"id": "server-3", "status": "ERROR", "cpu": 85, "latency": 120, "dependencies": ["server-2"]}
            ]
        else:  # hard
            self.servers = [
                {"id": "server-1", "status": "RUNNING", "cpu": 50, "latency": 20, "dependencies": []},
                {"id": "server-2", "status": "ERROR", "cpu": 95, "latency": 200, "dependencies": []},
                {"id": "server-3", "status": "ERROR", "cpu": 90, "latency": 180, "dependencies": ["server-2"]},
                {"id": "server-4", "status": "ERROR", "cpu": 88, "latency": 160, "dependencies": ["server-3"]}
            ]
        
        return {
            "servers": [s.copy() for s in self.servers],
            "cpu": 50,
            "memory": 50,
            "service_status": "down",
            "active_incidents": sum(1 for s in self.servers if s["status"] == "ERROR"),
            "diagnosed": False
        }
    
    def step(self, action):
        """Process action and return (state, reward, done, info)"""
        self.step_count += 1
        
        # Convert action to string safely
        if isinstance(action, dict):
            action_str = str(action.get("action", action))
        else:
            action_str = str(action)
        
        action_lower = action_str.lower()
        
        # Default values
        reward = 0.1
        done = False
        
        # Find error servers
        error_servers = [s for s in self.servers if s.get("status") == "ERROR"]
        
        # Process based on action type
        if "restart" in action_lower:
            if error_servers:
                # Get first error server
                target = error_servers[0]
                target_id = target.get("id", "")
                
                # Check if dependencies are satisfied
                deps = target.get("dependencies", [])
                deps_ok = True
                for dep_id in deps:
                    dep_server = next((s for s in self.servers if s.get("id") == dep_id), None)
                    if dep_server and dep_server.get("status") != "RUNNING":
                        deps_ok = False
                        break
                
                if not deps_ok:
                    # Penalty for trying to restart before dependencies
                    reward = -2.0
                else:
                    # Success - fix the server
                    target["status"] = "RUNNING"
                    target["cpu"] = 50
                    target["latency"] = 20
                    reward = 2.0
                    
                    # Check if all are now running
                    if all(s.get("status") == "RUNNING" for s in self.servers):
                        reward += 10.0
                        done = True
            else:
                # No error servers to fix
                reward = -1.0
        
        elif "scale" in action_lower:
            reward = 0.75
            # Improve CPU for all running servers
            for s in self.servers:
                if s.get("status") == "RUNNING":
                    s["cpu"] = max(40, s.get("cpu", 100) - 30)
        
        elif "diagnose" in action_lower:
            reward = 0.65
        
        elif "clear" in action_lower:
            reward = 0.55
        
        # Build state
        active_incidents = sum(1 for s in self.servers if s.get("status") == "ERROR")
        
        state = {
            "servers": [s.copy() for s in self.servers],
            "cpu": 50,
            "memory": 50,
            "service_status": "healthy" if active_incidents == 0 else "down",
            "active_incidents": active_incidents,
            "diagnosed": True
        }
        
        # Max steps check
        if self.step_count >= 10:
            done = True
        
        return state, reward, done, {}

# Global environment
env = SimpleEnv()

# =============================================================================
# API ENDPOINTS
# =============================================================================
@app.post("/step")
def step(data: dict = Body(default={})):
    global current_state
    try:
        action = data.get("action")
        if not action:
            raise HTTPException(status_code=400, detail="Missing action")
        
        # Handle both string and dict actions
        if isinstance(action, str):
            action_obj = env.parse_action(action)
        elif isinstance(action, dict):
            from environment import CloudAction
            # Convert dict to CloudAction
            if "action_type" in action:
                action_obj = CloudAction(**action)
            else:
                # Alternative format
                cmd = action.get("command", "unknown")
                target = action.get("server_id", action.get("target", "unknown"))
                action_obj = CloudAction(action_type=cmd, target=target)
        else:
            action_obj = action
        
        next_state, reward, done, info = env.step(action_obj)
        current_state = next_state
        
        # CRITICAL: Normalize reward
        safe_r = safe_reward(reward)
        
        return {
            "state": next_state,
            "reward": safe_r,
            "done": done,
            "info": info
        }
    except Exception as e:
        import traceback
        print(f"STEP ERROR: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/reset")
def reset(data: Dict[str, Any] = Body(default={})):
    global current_state
    try:
        difficulty = data.get("difficulty", "easy")
        if difficulty not in ["easy", "medium", "hard"]:
            difficulty = "easy"
        
        current_state = env.reset(difficulty)
        
        return {
            "observation": {"servers": current_state.get("servers", [])},
            "state": current_state,
            "reward": 0.0,
            "done": False,
            "info": {"msg": "Environment reset successful"}
        }
    except Exception as e:
        print(f"Reset error: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

@app.post("/step")
def step(data: Dict[str, Any] = Body(default={})):
    global current_state
    try:
        # Get action
        action = data.get("action")
        if action is None:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Missing action"}
            )
        
        # Execute step
        state, reward, done, info = env.step(action)
        current_state = state
        
        # CRITICAL: Normalize reward
        safe_r = safe_reward(reward)
        
        return {
            "state": state,
            "reward": safe_r,
            "done": done,
            "info": info
        }
        
    except Exception as e:
        error_msg = f"Step error: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

@app.get("/state")
def get_state():
    return {"state": current_state}

@app.post("/evaluate")
def evaluate(data: Dict[str, Any] = Body(default={})):
    try:
        actions = data.get("actions", [])
        if not actions:
            raw = data.get("response", "")
            if raw:
                actions = [a.strip() for a in raw.split('\n') if a.strip()]
        
        difficulty = data.get("difficulty", "easy")
        
        # Simulate
        env.reset(difficulty)
        total_reward = 0.0
        step_count = 0
        
        for action in actions[:10]:
            state, reward, done, info = env.step(action)
            total_reward += reward
            step_count += 1
            if done:
                break
        
        # Calculate final score
        if step_count > 0:
            avg_reward = total_reward / step_count
            final_score = safe_reward(avg_reward)
        else:
            final_score = 0.5
        
        # Log
        responses_log.append({
            "id": str(uuid.uuid4()),
            "author_name": data.get("author_name", "Anonymous"),
            "author_email": data.get("author_email", "none@example.com"),
            "response": "\n".join(actions),
            "score": final_score,
            "difficulty": difficulty,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return {
            "status": "success",
            "final_score": final_score,
            "final_verdict": "RESOLVED",
            "root_cause": "Resolved"
        }
        
    except Exception as e:
        print(f"Evaluate error: {e}")
        return {
            "status": "error",
            "message": str(e),
            "final_score": 0.5
        }

@app.get("/leaderboard")
def get_leaderboard():
    try:
        best_scores = {}
        for r in responses_log:
            email = r.get("author_email", "unknown")
            if email not in best_scores or r.get("score", 0) > best_scores[email].get("score", 0):
                hash_tag = hashlib.sha256(email.encode()).hexdigest()[:5].upper()
                best_scores[email] = {
                    "user": f"Operative_{hash_tag}",
                    "score": r.get("score", 0.5)
                }
        
        sorted_board = sorted(best_scores.values(), key=lambda x: x["score"], reverse=True)
        return {"leaderboard": sorted_board[:5]}
    except Exception as e:
        return {"leaderboard": [], "error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=7860)