from fastapi import FastAPI, Body, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os, uuid, hashlib
from datetime import datetime

app = FastAPI(title="CloudOps Simulator")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)
try:
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
except Exception:
    pass

from environment import CloudEnv, RECOVERY_ACTIONS
from grader import grade_scenario

responses_log = []
env = CloudEnv()

@app.get("/")
def home():
    f = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(f): return FileResponse(f)
    return {"status": "CloudOps API running", "endpoints": ["/reset", "/step", "/state", "/health"]}

@app.get("/health")
def health(): return {"status": "ok"}

@app.get("/reset")
def reset_get(): return {"info": "POST /reset with {difficulty}"}

@app.post("/reset")
def reset(data: dict = Body(default={})):
    try:
        result = env.reset(data.get("difficulty", "easy"))
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {**result, "state": env.state().model_dump()}

@app.post("/step")
def step(data: dict = Body(default={})):
    action = data.get("action")
    if action is None or action == "":
        raise HTTPException(400, "Missing action")
    state, reward, done, info = env.step(action)
    return {"state": state.model_dump(), "reward": reward, "done": done,
            "info": {**info, "score_change": reward}}

@app.get("/state")
def get_state():
    return {"state": env.state().model_dump()}

@app.get("/incident")
def incident(difficulty: str = "easy"):
    m = {"easy": "URGENT: API gateway down (502).", "medium": "WARNING: CPU 95%, Memory 85%.", "hard": "CRITICAL: Cascading failure."}
    return {"text": m.get(difficulty, m["easy"])}

@app.get("/simulate_agent")
def simulate(difficulty: str = "easy"):
    if difficulty not in RECOVERY_ACTIONS:
        raise HTTPException(400, "Invalid difficulty")
    return {"actions": list(RECOVERY_ACTIONS[difficulty])}

@app.post("/evaluate")
def evaluate(data: dict = Body(default={})):
    actions = data.get("actions")
    if actions is None:
        response = data.get("response", "")
        if not isinstance(response, str):
            raise HTTPException(400, "response must be text")
        actions = [line.strip() for line in response.splitlines() if line.strip()]
    if not isinstance(actions, list):
        raise HTTPException(400, "actions must be a list")
    difficulty = data.get("difficulty", "easy")
    # Evaluation is isolated so it cannot replace the active interactive episode.
    episode = CloudEnv()
    try:
        episode.reset(difficulty)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    result = grade_scenario(episode, actions[:episode.max_steps])
    responses_log.append({"id": str(uuid.uuid4()), "author_name": str(data.get("author_name", "Anonymous")),
                          "author_email": str(data.get("author_email", "none@example.com")),
                          "score": result["final_score"], "difficulty": episode.difficulty,
                          "timestamp": datetime.utcnow().isoformat()})
    return {"status": "success", **result,
            "root_cause": "Incident resolved" if episode.resolved else "Recovery incomplete",
            "friendly_rec": "" if episode.resolved else "Review remaining recovery actions."}

@app.get("/leaderboard")
def leaderboard():
    best = {}
    for r in responses_log:
        e = r["author_email"]
        if e not in best or r["score"] > best[e]["score"]:
            best[e] = {"user": f"Op_{hashlib.sha256(e.encode()).hexdigest()[:5].upper()}", "score": r["score"]}
    return {"leaderboard": sorted(best.values(), key=lambda x: x["score"], reverse=True)[:5]}

def main():
    import uvicorn; uvicorn.run("app:app", host="0.0.0.0", port=7860)

if __name__ == "__main__": main()