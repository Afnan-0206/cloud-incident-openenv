import subprocess
import sys

print("Testing inference.py locally...\n")

for task in ["easy", "medium", "hard"]:
    print(f"=== {task.upper()} ===")
    result = subprocess.run(
        [sys.executable, "inference.py", "--task", task],
        capture_output=True,
        text=True,
        env={"API_BASE_URL": "https://Afnan02-cloud-env.hf.space"}
    )
    
    print("STDOUT:")
    for line in result.stdout.strip().split('\n'):
        print(f"  {line}")
        if line.startswith("[END]"):
            # Extract rewards value
            parts = line.split()
            for part in parts:
                if part.startswith("rewards="):
                    val = float(part.split("=")[1])
                    print(f"\n  >>> Reward value: {val}")
                    if 0.0 < val < 1.0 and val not in [0.0, 1.0]:
                        print("  >>> ✅ PASS")
                    else:
                        print(f"  >>> ❌ FAIL: {val} not in (0,1)")
    
    if result.stderr:
        print("STDERR:", result.stderr[:200])
    
    print()

print("Test complete!")