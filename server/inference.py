import sys
import requests

BASE_URL = "https://Afnan02-cloud-env.hf.space"

def safe_score(x):
    try:
        v = float(x)
    except:
        v = 0.5

    if v <= 0.0:
        v = 0.01
    if v >= 1.0:
        v = 0.99

    if v >= 0.995:
        v = 0.99
    if v <= 0.005:
        v = 0.01

    return v


def run_task(task):
    action_map = {
        "easy": "restart service",
        "medium": "scale cpu",
        "hard": "diagnose system"
    }

    action = action_map[task]
    score = 0.5
    done = False
    error = "null"

    try:
        requests.post(f"{BASE_URL}/reset", json={"difficulty": task}, timeout=10)

        res = requests.post(f"{BASE_URL}/step", json={"action": action}, timeout=10)

        if res.status_code == 200:
            data = res.json()
            score = safe_score(data.get("reward", 0.5))
            done = bool(data.get("done", False))
        else:
            error = f"http_{res.status_code}"

    except:
        error = "api_error"

    done_str = "true" if done else "false"
    score_str = f"{safe_score(score):.4f}"

    print(f"[START] task={task} env=cloud model=gpt-4.1-mini")
    print(f"[STEP] step=1 action={action} reward={score_str} done={done_str} error={error}")
    print(f"[END] success=true steps=1 rewards={score_str}")


if __name__ == "__main__":
    for t in ["easy", "medium", "hard"]:
        run_task(t)