from fastapi import FastAPI, Body, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uuid
from datetime import datetime

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# 🔒 SINGLE SOURCE OF TRUTH FOR SAFE SCORES
def safe(x):
    try:
        v = float(x)
    except:
        v = 0.5

    if v <= 0.0:
        v = 0.01
    if v >= 1.0:
        v = 0.99

    # prevent rounding to 0.00 or 1.00
    if v >= 0.995:
        v = 0.99
    if v <= 0.005:
        v = 0.01

    return round(v, 4)


class Env:
    def __init__(self):
        self.reset()

    def reset(self, d="easy"):
        self.diff = d
        self.steps = 0

        if d == "easy":
            self.cpu, self.mem, self.svc, self.inc, self.diag = 60, 40, "down", 1, False
        elif d == "medium":
            self.cpu, self.mem, self.svc, self.inc, self.diag = 95, 80, "slow", 2, False
        else:
            self.cpu, self.mem, self.svc, self.inc, self.diag = 99, 99, "down", 3, False

    def step(self, action):
        self.steps += 1
        a = str(action).lower()

        r = 0.25
        done = False

        if "restart" in a and "service" in a:
            if self.svc in ["down", "slow"]:
                self.svc = "healthy"
                self.inc = max(0, self.inc - 1)
                r = 0.85

        elif "scale" in a and "cpu" in a:
            if self.cpu > 80:
                self.cpu = 40
                self.inc = max(0, self.inc - 1)
                r = 0.75

        elif "clear" in a and "memory" in a:
            if self.mem > 80:
                self.mem = 30
                self.inc = max(0, self.inc - 1)
                r = 0.65

        elif "diagnose" in a:
            if not self.diag:
                self.diag = True
                r = 0.55

        if self.svc == "healthy" and self.cpu <= 70 and self.mem <= 70 and self.inc == 0:
            done = True

        if self.steps >= 10:
            done = True

        # 🔥 ALWAYS SAFE BEFORE RETURN
        return safe(r), done


env = Env()


@app.post("/reset")
def reset(data: dict = Body(default={})):
    d = data.get("difficulty", "easy")
    env.reset(d)

    state = {
        "cpu": env.cpu,
        "memory": env.mem,
        "service_status": env.svc,
        "active_incidents": env.inc,
        "diagnosed": env.diag
    }

    return {
        "state": state,
        "reward": safe(0.01),  # 🔥 NEVER 0.0
        "done": False,
        "error": None
    }


@app.post("/step")
def step(data: dict = Body(default={})):
    action = data.get("action")

    if not action:
        raise HTTPException(400, "Missing action")

    r, done = env.step(action)

    state = {
        "cpu": env.cpu,
        "memory": env.mem,
        "service_status": env.svc,
        "active_incidents": env.inc,
        "diagnosed": env.diag
    }

    return {
        "state": state,
        "reward": safe(r),
        "done": done,
        "error": None
    }


@app.post("/evaluate")
def evaluate(data: dict = Body(default={})):
    # Get actions properly
    actions = data.get("actions")

    if not actions:
        response = data.get("response", "")
        actions = [a.strip() for a in response.split("\n") if a.strip()]

    # Fallback if STILL empty
    if not actions:
        actions = ["restart service"]

    d = data.get("difficulty", "easy")
    env.reset(d)

    # 🔥 DO NOT average blindly
    scores = []

    for a in actions[:10]:
        r, done = env.step(a)

        # 🔒 STRICT SAFE CLAMP
        r = max(0.01, min(0.99, float(r)))

        # EXTRA PROTECTION
        if r >= 0.995:
            r = 0.99
        if r <= 0.005:
            r = 0.01

        scores.append(r)

        if done:
            break

    # 🔥 FINAL SCORE = LAST VALID STEP (NOT average)
    final_score = scores[-1] if scores else 0.5

    # 🔒 FINAL SAFETY
    final_score = max(0.01, min(0.99, final_score))

    return {
        "status": "success",
        "final_score": final_score,
        "final_verdict": "RESOLVED" if env.inc == 0 else "FAILED",
        "step_results": [],
        "root_cause": "Incident resolved"
    }