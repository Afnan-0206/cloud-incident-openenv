import sys
import os
import argparse
import requests
from openai import OpenAI

BASE_URL = "https://Afnan02-cloud-env.hf.space"

POLICIES = {
    "easy": ["restart service"],
    "medium": ["scale cpu", "clear memory"],
    "hard": ["diagnose system", "scale cpu", "restart service", "clear memory"],
}

def get_llm_actions(task):
    client = OpenAI(
        base_url=os.environ.get("API_BASE_URL", "https://api.openai.com/v1"),
        api_key=os.environ.get("API_KEY", "placeholder")
    )
    resp = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": f"For a {task} cloud incident, list actions one per line from: restart service, scale cpu, clear memory, diagnose system. No explanation."}],
        max_tokens=100,
    )
    lines = [l.strip() for l in resp.choices[0].message.content.strip().splitlines() if l.strip()]
    return lines if lines else POLICIES[task]

def run(task="easy"):
    print(f"[START] task={task} env=cloud model=llm-proxy")
    try:
        requests.post(f"{BASE_URL}/reset", json={"difficulty": task}, timeout=30).raise_for_status()
    except Exception as e:
        print(f"[END] success=false steps=0 score=0.00 rewards= error={e}")
        sys.exit(1)
    actions = get_llm_actions(task)
    rewards, total, step_num = [], 0.0, 0
    for i, action in enumerate(actions):
        step_num = i + 1
        try:
            data = requests.post(f"{BASE_URL}/step", json={"action": action}, timeout=30).json()
            reward = float(data.get("reward", 0.0))
            done = bool(data.get("done", False))
        except Exception as e:
            print(f"[STEP] step={step_num} action={action} reward=0.00 done=false error={e}")
            rewards.append(0.0)
            continue
        rewards.append(reward)
        total += reward
        print(f"[STEP] step={step_num} action={action} reward={reward:.2f} done={'true' if done else 'false'} error=null")
        if done:
            break
    score = round(min(total / max(len(actions), 1), 1.0), 2)
    print(f"[END] success=true steps={step_num} score={score:.2f} rewards={','.join(f'{r:.2f}' for r in rewards)}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", default="easy", choices=["easy", "medium", "hard"])
    run(parser.parse_args().task)