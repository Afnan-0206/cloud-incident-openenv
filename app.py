from fastapi import FastAPI
from environment import CloudEnv

app = FastAPI()
env = CloudEnv()

@app.get("/")
def home():
    return {"message": "Cloud Incident Response Env Running 🚀"}

@app.get("/reset")
def reset():
    return env.reset()

@app.get("/state")
def state():
    return env.state

@app.get("/step")
def step(action: str):
    state, reward, done, _ = env.step(action)
    return {
        "state": state,
        "reward": reward,
        "done": done
    }


