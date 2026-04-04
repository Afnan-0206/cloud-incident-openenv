import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from env.core import CloudEnv

env = CloudEnv()
fails = []

def check(name, actual, expected):
    ok = actual == expected
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}: got {actual}, expected {expected}")
    if not ok:
        fails.append(name)

# Rule 4: restart healthy server -> -1
env.reset("easy")
r = env.step({"command": "RESTART", "server_id": "server-1"})
check("Rule4 restart healthy", r["reward"], -1.0)

# Rule 5: invalid server_id -> -2
env.reset("easy")
r = env.step({"command": "RESTART", "server_id": "server-99"})
check("Rule5 invalid server", r["reward"], -2.0)

# Rule 1: correct restart ERROR -> +2 (easy has no deps)
# Rule 6: all RUNNING -> +10 bonus, done=True
# Combined: 2.0 + 10.0 = 12.0
env.reset("easy")
r = env.step({"command": "RESTART", "server_id": "server-2"})
check("Rule1+6 restart ERROR + all running", r["reward"], 12.0)
check("Rule6 done=True", r["done"], True)

# Rule 3: restart before dep fixed -> -2
env.reset("medium")
r = env.step({"command": "RESTART", "server_id": "server-3"})
check("Rule3 restart before dep", r["reward"], -2.0)

# Rule 1+2: fix dep with waiting dependents -> +2 + +3 = +5
env.reset("medium")
r = env.step({"command": "RESTART", "server_id": "server-2"})
check("Rule1+2 fix dep first", r["reward"], 5.0)

# Rule 7: max steps
env.reset("easy")
for i in range(10):
    r = env.step({"command": "RESTART", "server_id": "server-1"})
check("Rule7 max steps done", r["done"], True)

# Hard walkthrough: server-2 -> server-3 -> server-4
env.reset("hard")
r2 = env.step({"command": "RESTART", "server_id": "server-2"})
check("Hard server-2 reward", r2["reward"], 5.0)  # +2 restart + +3 dep bonus
r3 = env.step({"command": "RESTART", "server_id": "server-3"})
check("Hard server-3 reward", r3["reward"], 5.0)  # +2 restart + +3 dep bonus
r4 = env.step({"command": "RESTART", "server_id": "server-4"})
check("Hard server-4 reward", r4["reward"], 12.0)  # +2 restart + +10 all running
check("Hard done", r4["done"], True)

print()
if fails:
    print(f"FAILED: {len(fails)} checks")
    for f in fails:
        print(f"  - {f}")
    sys.exit(1)
else:
    print("ALL RULE CHECKS PASSED")
