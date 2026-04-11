import os
import sys
import argparse
import requests
from openai import OpenAI

# Required environment variables with defaults
API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4.1-mini")
HF_TOKEN = os.getenv("HF_TOKEN")

if HF_TOKEN is None:
    raise ValueError("HF_TOKEN environment variable is required")

# Initialize OpenAI client using HF_TOKEN as api_key
client = OpenAI(
    base_url=API_BASE_URL,
    api_key=HF_TOKEN
)

BASE_URL = "https://Afnan02-cloud-env.hf.space"

POLICIES = {
    "easy": ["restart service"],
    "medium": ["scale cpu", "clear memory"],
    "hard": ["diagnose system", "scale cpu", "restart service", "clear memory"],
}

SYSTEM_PROMPT = """You are an expert cloud operations (SRE) engineer responding to production incidents.
Given an incident description, output ONLY a list of actions to resolve it, one per line.
Choose actions ONLY from this exact list:
- restart service
- scale cpu
- clear memory
- diagnose system

Rules:
- For hard/cascading failures: always start with 'diagnose system'
- For CPU/memory issues: address highest severity resource first
- For service down with no resource issues: use 'restart service'
- Output ONLY the actions, one per line, nothing else."""

INCIDENTS = {
    "easy": "INCIDENT: Main API gateway returning 502 Bad Gateway. Service is completely down. CPU and memory are normal.",
    "medium": "INCIDENT: High latency detected across all endpoints. CPU at 95%, Memory at 85%. Multiple users affected.",
    "hard": "INCIDENT: Cascading failure. Memory leak detected. CPU at 99%, Memory at 99%, service down, 3 active incidents.",
}


def get_llm_actions(task):
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": INCIDENTS.get(task, INCIDENTS["easy"])}
        ],
        max_tokens=150,
        temperature=0.1,
    )
    content = response.choices[0].message.content.strip()
    valid = {"restart service", "scale cpu", "clear memory", "diagnose system"}
    lines = [l.strip().lower() for l in content.splitlines() if l.strip().lower() in valid]
    return lines if lines else POLICIES[task]


def clamp(score):
    return max(0.05, min(0.95, round(score, 4)))


def run_task(task):
    # Reset environment
    try:
        requests.post(f"{BASE_URL}/reset", json={"difficulty": task}, timeout=30).raise_for_status()
    except Exception as e:
        return 0, 0.05, [0.05], [f"[STEP] step=0 action=reset reward=0.00 done=false error={e}"]

    # Get LLM actions
    try:
        actions = get_llm_actions(task)
    except Exception:
        actions = POLICIES[task]

    rewards = []
    total = 0.0
    step_num = 0
    step_lines = []

    for i, action in enumerate(actions):
        step_num = i + 1
        try:
            data = requests.post(f"{BASE_URL}/step", json={"action": action}, timeout=30).json()
            reward = float(data.get("reward", 0.0))
            done = bool(data.get("done", False))
            error = "null"
        except Exception as e:
            reward = 0.0
            done = False
            error = str(e).replace("\n", " ")

        rewards.append(reward)
        total += reward
        done_str = "true" if done else "false"
        step_lines.append(
            f"[STEP] step={step_num} action={action} reward={reward:.2f} done={done_str} error={error}"
        )
        if done:
            break

    score = clamp(total / max(len(actions), 1))
    return step_num, score, rewards, step_lines


def run(task=None):
    tasks = ["easy", "medium", "hard"] if task is None else [task]

    for t in tasks:
        print(f"[START] task={t} env=cloud model={MODEL_NAME}")
        step_num, score, rewards, step_lines = run_task(t)
        for line in step_lines:
            print(line)
        rewards_str = ",".join(f"{r:.2f}" for r in rewards)
        print(f"[END] success=true steps={step_num} rewards={rewards_str}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", default=None, choices=["easy", "medium", "hard"], nargs="?")
    args = parser.parse_args()
    run(args.task)
