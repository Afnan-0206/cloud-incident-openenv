"""Agent execution with optional explicitly configured model proxy and real episode scores."""
import argparse
import os
import sys
from environment import CloudEnv
from grader import grade_environment

def llm_action(env):
    """Use model only when a proxy URL and key have been explicitly configured."""
    if not (os.getenv("API_BASE_URL") and os.getenv("API_KEY")):
        return env.next_actions()[0]
    try:
        from openai import OpenAI
        client = OpenAI(base_url=os.environ["API_BASE_URL"], api_key=os.environ["API_KEY"])
        response = client.chat.completions.create(
            model=os.getenv("MODEL_NAME", "gpt-4.1-mini"),
            messages=[{"role":"user","content":f"Scenario: {env.difficulty}. State: {env.state().model_dump()}. "
                      "Choose one action: restart service, scale cpu, clear memory, diagnose system."}],
            max_tokens=20, temperature=0.0)
        return response.choices[0].message.content.strip()
    except Exception:
        # Do not fabricate a successful model action on failure.
        return "unknown"

def run_task(task):
    env = CloudEnv()
    env.reset(task)
    model = os.getenv("MODEL_NAME", "gpt-4.1-mini") if os.getenv("API_BASE_URL") and os.getenv("API_KEY") else "deterministic-baseline"
    print(f"[START] task={task} env=cloud model={model}")
    while not env.done:
        action = llm_action(env)
        _, reward, done, info = env.step(action)
        label = info["step_result"]["action_str"]
        print(f"[STEP] step={env.step_count} action={label} reward={reward:.2f} done={str(done).lower()} error=null")
    score = grade_environment(env, task)
    print(f"[END] success={str(env.resolved).lower()} steps={env.step_count} rewards={score:.2f}")
    sys.stdout.flush()

def run(task=None):
    for difficulty in ([task] if task else ["easy", "medium", "hard"]):
        run_task(difficulty)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", choices=["easy", "medium", "hard"])
    run(parser.parse_args().task)
