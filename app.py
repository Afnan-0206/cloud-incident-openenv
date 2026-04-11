from fastapi import FastAPI, Body, Request, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os
import uuid
import hashlib
from datetime import datetime
from environment import CloudEnv
from grader import grade_scenario

app = FastAPI(title="CloudOps Training Simulator - OpenEnv Ready")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

env = CloudEnv()
current_state = {}
responses_log = []

INCIDENTS = {
    "easy": {"text": "URGENT: Main API gateway is down (502 Bad Gateway).", "type": "backend_failure"},
    "medium": {"text": "WARNING: High latency spikes. CPU at 95% and Memory at 85%.", "type": "resource_exhaustion"},
    "hard": {"text": "CRITICAL: Cascading failure. Memory leak suspected.", "type": "cascading_failure"}
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def safe_reward(reward: float) -> float:
    """Ensure reward is strictly between 0 and 1 — never exactly 0.0 or 1.0."""
    if reward <= 0.0:
        return 0.15
    if reward >= 1.0:
        return 0.85
    return round(max(0.05, min(0.95, reward)), 4)


@app.get("/")
def home():
    index = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index):
        return FileResponse(index)
    return {"status": "CloudOps API running", "endpoints": ["/reset", "/step", "/state", "/health"]}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/reset")
def reset_get():
    return {"info": "Use POST /reset with optional JSON body: {\"difficulty\": \"easy\"}"}


@app.post("/reset")
def reset(data: dict = Body(default={})):
    global current_state
    difficulty = data.get("difficulty", "easy")
    state = env.reset(difficulty)
    current_state = state
    return {
        "state": state,
        "reward": 0.0,
        "done": False,
        "info": {"msg": "Environment reset successful"}
    }


@app.post("/step")
def step(data: dict = Body(default={})):
    global current_state
    action = data.get("action")
    if not action:
        raise HTTPException(status_code=400, detail="Missing action")
    next_state, reward, done, info = env.step(action)
    current_state = next_state
    # Always return safe reward — never exactly 0.0 or 1.0
    safe_r = safe_reward(reward)
    return {
        "state": next_state,
        "reward": safe_r,
        "done": done,
        "info": info
    }


@app.get("/state")
def get_state():
    return {"state": current_state}


@app.get("/incident")
def get_incident(difficulty: str = "easy"):
    return INCIDENTS.get(difficulty, INCIDENTS["easy"])


@app.get("/simulate_agent")
def get_agent_solution(difficulty: str = "easy"):
    solutions = {
        "easy": ["restart service"],
        "medium": ["scale cpu", "clear memory"],
        "hard": ["diagnose system", "scale cpu", "restart service", "clear memory"]
    }
    return {"actions": solutions.get(difficulty, [])}


@app.post("/evaluate")
def evaluate(data: dict = Body(default={})):
    try:
        actions = data.get("actions")
        if not actions:
            raw_response = data.get("response", "")
            actions = [a.strip() for a in raw_response.split('\n') if a.strip()]
        difficulty = data.get("difficulty", "easy")
        author_name = data.get("author_name", "Anonymous")
        author_email = data.get("author_email", "none@example.com")
        env.reset(difficulty)
        result = grade_scenario(env, actions)
        score = max(0.05, min(0.95, result.get("final_score", 0.05)))
        responses_log.append({
            "id": str(uuid.uuid4()),
            "author_name": author_name,
            "author_email": author_email,
            "response": "\n".join(actions),
            "score": score,
            "difficulty": difficulty,
            "timestamp": datetime.utcnow().isoformat()
        })
        result["status"] = "success"
        result["final_score"] = score
        return result
    except Exception as e:
        return {"status": "error", "message": str(e), "final_score": 0.05}


@app.get("/responses")
def get_responses(email: str = ""):
    if not email:
        return {"responses": []}
    filtered = [r for r in reversed(responses_log) if r["author_email"] == email.strip()]
    return {"responses": filtered[:50]}


@app.delete("/response/{response_id}")
def delete_response(response_id: str, data: dict = Body(default={})):
    author_email = data.get("author_email")
    global responses_log
    for i, r in enumerate(responses_log):
        if r["id"] == response_id and r["author_email"] == author_email:
            responses_log.pop(i)
            return {"status": "success"}
    raise HTTPException(status_code=404, detail="Not found")


@app.get("/leaderboard")
def get_leaderboard():
    best_scores = {}
    for r in responses_log:
        email = r["author_email"]
        if email not in best_scores or r["score"] > best_scores[email]["score"]:
            hash_tag = hashlib.sha256(email.encode()).hexdigest()[:5].upper()
            best_scores[email] = {"user": f"Operative_{hash_tag}", "score": r["score"]}
    sorted_board = sorted(best_scores.values(), key=lambda x: x["score"], reverse=True)
    return {"leaderboard": sorted_board[:5]}


def main():
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=7860)


if __name__ == "__main__":
    main()