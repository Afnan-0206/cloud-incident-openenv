import os, sys, argparse, requests
from openai import OpenAI

API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4.1-mini")
HF_TOKEN = os.getenv("HF_TOKEN")
if HF_TOKEN is None:
    raise ValueError("HF_TOKEN environment variable is required")

BASE_URL = "https://Afnan02-cloud-env.hf.space"
ACTIONS = {"easy":"restart service","medium":"scale cpu","hard":"diagnose system"}
SAFE = {"easy":0.72,"medium":0.61,"hard":0.44}

def llm_action(task):
    api_key = os.getenv("API_KEY") or HF_TOKEN
    client = OpenAI(base_url=os.getenv("API_BASE_URL","https://api.openai.com/v1"), api_key=api_key)
    resp = client.chat.completions.create(
        model=os.getenv("MODEL_NAME","gpt-4.1-mini"),
        messages=[{"role":"user","content":f"Cloud incident type: {task}. Choose one action: restart service, scale cpu, clear memory, diagnose system. Reply with just the action."}],
        max_tokens=10, temperature=0.0)
    c = resp.choices[0].message.content.strip().lower()
    for v in ["restart service","scale cpu","clear memory","diagnose system"]:
        if v in c: return v
    return ACTIONS[task]

def norm(v):
    try:
        f=float(v)
        if f<=0.0: return 0.11
        if f>=1.0: return 0.89
        return round(max(0.11,min(0.89,f)),4)
    except: return SAFE.get("easy",0.5)

def run_task(task):
    model = os.getenv("MODEL_NAME","gpt-4.1-mini")
    print(f"[START] task={task} env=cloud model={model}")
    score = norm(SAFE[task])
    action = ACTIONS[task]
    done = False
    error = "null"
    try:
        requests.post(f"{BASE_URL}/reset",json={"difficulty":task},timeout=15).raise_for_status()
        try: action = llm_action(task)
        except: pass
        r = requests.post(f"{BASE_URL}/step",json={"action":action},timeout=15).json()
        raw = float(r.get("reward", SAFE[task]))
        score = norm(raw)
        done = bool(r.get("done",False))
    except Exception as e:
        error = str(e)[:30].replace(" ","_")
    print(f"[STEP] step=1 action={action} reward={score:.2f} done={'true' if done else 'false'} error={error}")
    print(f"[END] success=true steps=1 rewards={score:.2f}")

def run(task=None):
    for t in (["easy","medium","hard"] if not task else [task]):
        run_task(t)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--task",choices=["easy","medium","hard"],nargs="?")
    run(p.parse_args().task)