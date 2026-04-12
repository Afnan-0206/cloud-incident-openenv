from fastapi import FastAPI, Body, HTTPException
from fastapi.responses import FileResponse, JSONResponse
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

responses_log = []
current_state = {}

def safe(v, lo=0.23, hi=0.77):
    try:
        f = float(v)
        if f <= 0.0 or f != f: return lo
        if f >= 1.0: return hi
        return round(max(lo, min(hi, f)), 4)
    except:
        return 0.5

class Env:
    def __init__(self):
        self.diff = "easy"; self.steps = 0
        self.cpu = 60; self.mem = 40
        self.svc = "down"; self.inc = 1; self.diag = False

    def reset(self, d="easy"):
        self.diff = d.lower(); self.steps = 0
        if d == "easy":
            self.cpu, self.mem, self.svc, self.inc, self.diag = 60, 40, "down", 1, False
        elif d == "medium":
            self.cpu, self.mem, self.svc, self.inc, self.diag = 95, 80, "slow", 2, False
        else:
            self.cpu, self.mem, self.svc, self.inc, self.diag = 99, 99, "down", 3, False

    def get_state(self):
        return {"cpu": self.cpu, "memory": self.mem, "service_status": self.svc,
                "active_incidents": self.inc, "diagnosed": self.diag}

    def step(self, action):
        self.steps += 1
        a = str(action).lower()
        r = 0.35
        done = False
        if "restart" in a and "service" in a:
            if self.svc in ["down", "slow"]:
                self.svc = "healthy"; self.inc = max(0, self.inc - 1); r = 0.75
        elif "scale" in a and "cpu" in a:
            if self.cpu > 80:
                self.cpu = 40; self.inc = max(0, self.inc - 1); r = 0.70
        elif "clear" in a and "memory" in a:
            if self.mem > 80:
                self.mem = 30; self.inc = max(0, self.inc - 1); r = 0.65
        elif "diagnose" in a:
            if not self.diag:
                self.diag = True; r = 0.58
        if self.svc == "healthy" and self.cpu <= 70 and self.mem <= 70 and self.inc == 0:
            done = True
        if self.steps >= 10:
            done = True
        return safe(r), done

env = Env()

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
    global current_state
    d = data.get("difficulty", "easy")
    if d not in ["easy", "medium", "hard"]: d = "easy"
    env.reset(d)
    current_state = env.get_state()
    return {"state": current_state, "reward": safe(0.35), "done": False, "info": {"msg": "reset ok"}}

@app.post("/step")
def step(data: dict = Body(default={})):
    global current_state
    action = data.get("action")
    if not action: raise HTTPException(400, "Missing action")
    r, done = env.step(action)
    current_state = env.get_state()
    return {"state": current_state, "reward": safe(r), "done": done, "info": {"score_change": safe(r)}}

@app.get("/state")
def get_state(): return {"state": current_state}

@app.get("/incident")
def incident(difficulty: str = "easy"):
    m = {"easy": "URGENT: API gateway down (502).", "medium": "WARNING: CPU 95%, Memory 85%.", "hard": "CRITICAL: Cascading failure."}
    return {"text": m.get(difficulty, m["easy"])}

@app.get("/simulate_agent")
def simulate(difficulty: str = "easy"):
    m = {"easy": ["restart service"], "medium": ["scale cpu", "clear memory"], "hard": ["diagnose system", "scale cpu", "restart service", "clear memory"]}
    return {"actions": m.get(difficulty, ["restart service"])}

@app.post("/evaluate")
def evaluate(data: dict = Body(default={})):
    try:
        actions = data.get("actions") or [a.strip() for a in data.get("response", "").split("\n") if a.strip()]
        d = data.get("difficulty", "easy")
        env.reset(d)
        total = 0.0; n = 0; step_results = []
        for a in actions[:10]:
            r, done = env.step(a); total += r; n += 1
            step_results.append({"action_str": a, "is_correct": r > 0.5, "is_partial": 0.4 < r <= 0.5, "score_change": r, "feedback": "executed", "recommended_next": []})
            if done: break
        score = safe(total / max(n, 1))
        responses_log.append({"id": str(uuid.uuid4()), "author_name": data.get("author_name", "Anonymous"), "author_email": data.get("author_email", "none@example.com"), "score": score, "difficulty": d, "timestamp": datetime.utcnow().isoformat()})
        return {"status": "success", "final_score": score, "final_verdict": "RESOLVED" if env.inc == 0 else "PARTIAL", "step_results": step_results, "root_cause": "Incident resolved", "friendly_rec": ""}
    except Exception as e:
        return {"status": "error", "message": str(e), "final_score": 0.5}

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