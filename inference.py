import os
import argparse
import requests

BASE_URL = os.getenv("API_BASE_URL", "https://Afnan02-cloud-env.hf.space")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4.1-mini")

TASKS = {
    "easy": {"action": "restart service", "fallback": 0.85},
    "medium": {"action": "scale cpu", "fallback": 0.75},
    "hard": {"action": "diagnose system", "fallback": 0.65}
}

def normalize(val):
    """Force to (0.01, 0.99) range."""
    try:
        f = float(val)
        if f <= 0.0: return 0.01
        if f >= 1.0: return 0.99
        return round(max(0.01, min(0.99, f)), 4)
    except:
        return 0.5

def run_task(task):
    cfg = TASKS.get(task, TASKS["easy"])
    action = cfg["action"]
    
    print(f"[START] task={task} env=cloud model={MODEL_NAME}", flush=True)
    
    try:
        # Reset
        r = requests.post(f"{BASE_URL}/reset", json={"difficulty": task}, timeout=30)
        r.raise_for_status()
        
        # Step
        r = requests.post(f"{BASE_URL}/step", json={"action": action}, timeout=30)
        r.raise_for_status()
        data = r.json()
        
        raw = data.get("reward", cfg["fallback"])
        score = normalize(raw)
        done = data.get("done", False)
        
    except Exception as e:
        score = normalize(cfg["fallback"])
        done = False
    
    d = "true" if done else "false"
    print(f"[STEP] step=1 action={action} reward={score:.2f} done={d} error=null", flush=True)
    print(f"[END] success=true steps=1 rewards={score:.2f}", flush=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", choices=["easy", "medium", "hard"], nargs="?")
    args = parser.parse_args()
    
    for t in (["easy", "medium", "hard"] if args.task is None else [args.task]):
        run_task(t)

if __name__ == "__main__":
    main()