"""
validate.py — OpenEnv compliance and runtime validation.
Tests all 7 reward rules, all 3 scenarios, and the full inference stdout format.
"""

import sys
import os
import json
import re
import subprocess

# Ensure env package is importable
sys.path.insert(0, os.path.dirname(__file__))

from env.core import CloudEnv

PASS = "[PASS]"
FAIL = "[FAIL]"
results = []

def check(label, condition, detail=""):
    status = PASS if condition else FAIL
    msg = f"{status} {label}" + (f" — {detail}" if detail else "")
    print(msg)
    results.append((status, label))
    return condition

# ─────────────────────────────────────────────
# 1. Imports & Instantiation
# ─────────────────────────────────────────────
print("\n=== 1. Import & Instantiation ===")
try:
    env = CloudEnv()
    check("CloudEnv instantiation", True)
except Exception as e:
    check("CloudEnv instantiation", False, str(e))
    sys.exit(1)

# ─────────────────────────────────────────────
# 2. reset() output schema
# ─────────────────────────────────────────────
print("\n=== 2. reset() Schema ===")
for task in ["easy", "medium", "hard"]:
    result = env.reset(task)
    check(f"reset({task}) has 'observation'", "observation" in result)
    check(f"reset({task}) has 'reward'", "reward" in result)
    check(f"reset({task}) has 'done'", "done" in result)
    check(f"reset({task}) has 'info'", "info" in result)
    check(f"reset({task}) reward == 0.0", result["reward"] == 0.0)
    check(f"reset({task}) done == False", result["done"] == False)
    check(f"reset({task}) observation has 'servers'", "servers" in result["observation"])
    servers = result["observation"]["servers"]
    check(f"reset({task}) server count", {
        "easy": lambda n: n == 2,
        "medium": lambda n: n == 3,
        "hard": lambda n: n == 4,
    }[task](len(servers)), f"got {len(servers)}")
    for s in servers:
        for key in ["id", "status", "cpu", "latency", "dependencies"]:
            check(f"  server '{s.get('id','?')}' has '{key}'", key in s)
        check(f"  server status valid", s["status"] in ("RUNNING", "ERROR"))
        check(f"  cpu in [0,100]", 0 <= s["cpu"] <= 100)
        check(f"  latency >= 0", s["latency"] >= 0)

# ─────────────────────────────────────────────
# 3. step() schema
# ─────────────────────────────────────────────
print("\n=== 3. step() Schema ===")
env.reset("easy")
action = {"command": "RESTART", "server_id": "server-2"}
r = env.step(action)
check("step() has 'observation'", "observation" in r)
check("step() has 'reward'", "reward" in r)
check("step() has 'done'", "done" in r)
check("step() has 'info'", "info" in r)
check("step() reward is float", isinstance(r["reward"], float))
check("step() done is bool", isinstance(r["done"], bool))

# ─────────────────────────────────────────────
# 4. Reward Rules
# ─────────────────────────────────────────────
print("\n=== 4. Reward Rules ===")

# Rule 4: restart healthy server → -1
env.reset("easy")
r = env.step({"command": "RESTART", "server_id": "server-1"})
check("Rule 4: restart RUNNING server → reward -1.0", r["reward"] == -1.0, f"got {r['reward']}")

# Rule 5: invalid server_id → -2
env.reset("easy")
r = env.step({"command": "RESTART", "server_id": "server-99"})
check("Rule 5: invalid server_id → reward -2.0", r["reward"] == -2.0, f"got {r['reward']}")

# Rule 1: restart ERROR no deps → +2
env.reset("easy")
r = env.step({"command": "RESTART", "server_id": "server-2"})
check("Rule 1: restart ERROR (no deps) → reward +2.0", r["reward"] == 2.0, f"got {r['reward']}")

# Rule 6: all RUNNING → additional +10 and done=True
env.reset("easy")
r = env.step({"command": "RESTART", "server_id": "server-2"})
check("Rule 6: all RUNNING → done=True", r["done"] == True, f"done={r['done']}")
check("Rule 6: all RUNNING → reward includes +10", r["reward"] == 12.0, f"got {r['reward']}")

# Rule 3: restart before dependency fixed → -2
env.reset("medium")
r = env.step({"command": "RESTART", "server_id": "server-3"})  # depends on server-2 (ERROR)
check("Rule 3: restart before dep fixed → reward -2.0", r["reward"] == -2.0, f"got {r['reward']}")

# Rule 1 + Rule 2: fix dep first, dependents waiting → +2 + +3
env.reset("medium")
r = env.step({"command": "RESTART", "server_id": "server-2"})  # server-3 depends on it
check("Rule 1+2: fix dep with waiting dependents → +5.0", r["reward"] == 5.0, f"got {r['reward']}")

# Rule 7: max steps → done=True
env.reset("easy")
env.step({"command": "RESTART", "server_id": "server-1"})  # -1 (healthy)
for _ in range(9):
    r = env.step({"command": "RESTART", "server_id": "server-1"})
check("Rule 7: max steps → done=True", r["done"] == True, f"done={r['done']}")

# ─────────────────────────────────────────────
# 5. Hard scenario full walkthrough
# ─────────────────────────────────────────────
print("\n=== 5. Hard Scenario Walkthrough ===")
env.reset("hard")
# Correct order: server-2 → server-3 → server-4
r2 = env.step({"command": "RESTART", "server_id": "server-2"})
check("Hard: restart server-2 (dep of chain)", r2["reward"] >= 2.0, f"reward={r2['reward']}")
r3 = env.step({"command": "RESTART", "server_id": "server-3"})
check("Hard: restart server-3 after server-2 fixed", r3["reward"] >= 2.0, f"reward={r3['reward']}")
r4 = env.step({"command": "RESTART", "server_id": "server-4"})
check("Hard: restart server-4 → all RUNNING → done", r4["done"] == True, f"done={r4['done']}")
check("Hard: final step reward includes +10 completion bonus", r4["reward"] >= 12.0, f"reward={r4['reward']}")

# ─────────────────────────────────────────────
# 6. Inference stdout format
# ─────────────────────────────────────────────
print("\n=== 6. Inference stdout format ===")
for task in ["easy", "medium", "hard"]:
    proc = subprocess.run(
        [sys.executable, "inference.py", "--task", task],
        capture_output=True, text=True, cwd=os.path.dirname(__file__)
    )
    out = proc.stdout.strip()
    lines = out.splitlines()

    check(f"[{task}] exits with code 0", proc.returncode == 0, proc.stderr[:200] if proc.returncode != 0 else "")
    check(f"[{task}] first line is [START]", lines[0].startswith("[START]") if lines else False, lines[0] if lines else "empty")
    check(f"[{task}] last line is [END]", lines[-1].startswith("[END]") if lines else False, lines[-1] if lines else "empty")

    start_line = lines[0] if lines else ""
    check(f"[{task}] [START] has task=", f"task={task}" in start_line)
    check(f"[{task}] [START] has env=", "env=" in start_line)
    check(f"[{task}] [START] has model=", "model=" in start_line)

    end_line = lines[-1] if lines else ""
    check(f"[{task}] [END] has success=", "success=" in end_line)
    check(f"[{task}] [END] has steps=", "steps=" in end_line)
    check(f"[{task}] [END] has rewards=", "rewards=" in end_line)

    # Check lowercase booleans in [END]
    check(f"[{task}] [END] success is lowercase bool", re.search(r"success=(true|false)", end_line) is not None, end_line)

    # Check [STEP] lines
    step_lines = [l for l in lines if l.startswith("[STEP]")]
    for sl in step_lines:
        check(f"[{task}] [STEP] has reward=X.XX format", re.search(r"reward=-?\d+\.\d{2}", sl) is not None, sl)
        check(f"[{task}] [STEP] has done=true|false", re.search(r"done=(true|false)", sl) is not None, sl)
        check(f"[{task}] [STEP] has error=", "error=" in sl, sl)

    print(f"\n  --- {task.upper()} stdout ---")
    print(out)
    print()

# ─────────────────────────────────────────────
# Summary
# ─────────────────────────────────────────────
print("\n" + "="*50)
passes = sum(1 for s, _ in results if s == PASS)
fails  = sum(1 for s, _ in results if s == FAIL)
print(f"TOTAL: {passes} passed, {fails} failed out of {len(results)} checks")
if fails:
    print("\nFailed checks:")
    for s, label in results:
        if s == FAIL:
            print(f"  {FAIL} {label}")
    sys.exit(1)
else:
    print("\nAll checks passed — OpenEnv compliant!")
