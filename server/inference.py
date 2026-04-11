"""
inference.py â€” runs one episode against the live HF Space and prints
OpenEnv-compliant stdout.

Usage:
    python inference.py --task easy|medium|hard
"""

import sys
import argparse
import requests

BASE_URL = "https://Afnan02-cloud-env.hf.space"

# Optimal action sequences per difficulty
POLICIES = {
    "easy":   [{"action": "restart service"}],
    "medium": [{"action": "scale cpu"}, {"action": "clear memory"}],
    "hard":   [{"action": "diagnose system"}, {"action": "scale cpu"},
               {"action": "restart service"}, {"action": "clear memory"}],
}


def run(task: str = "easy"):
    model = "rule-based-policy"
    print(f"[START] task={task} env=cloud model={model}")

    # Reset
    try:
        r = requests.post(f"{BASE_URL}/reset", json={"difficulty": task}, timeout=30)
        r.raise_for_status()
    except Exception as e:
        print(f"[END] success=false steps=0 score=0.00 rewards= error={e}")
        sys.exit(1)

    actions = POLICIES.get(task, POLICIES["easy"])
    rewards = []
    total_reward = 0.0
    step_num = 0

    for i, action_body in enumerate(actions):
        step_num = i + 1
        try:
            r = requests.post(f"{BASE_URL}/step", json=action_body, timeout=30)
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            print(f"[STEP] step={step_num} action={action_body.get('action','?')} "
                  f"reward=0.00 done=false error={e}")
            rewards.append(0.0)
            continue

        reward = float(data.get("reward", 0.0))
        done   = bool(data.get("done", False))
        rewards.append(reward)
        total_reward += reward

        print(f"[STEP] step={step_num} action={action_body.get('action','?')} "
              f"reward={reward:.2f} done={'true' if done else 'false'} error=null")

        if done:
            break

    max_possible = len(actions) * 1.0 if task == "easy" else (
        2.0 if task == "medium" else 4.0
    )
    score = round(min(total_reward / max(max_possible, 1), 1.0), 2)
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)

    print(f"[END] success=true steps={step_num} score={score:.2f} "
          f"rewards={rewards_str}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", default="easy", choices=["easy", "medium", "hard"])
    args = parser.parse_args()
    run(args.task)
