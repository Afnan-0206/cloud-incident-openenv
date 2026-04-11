import requests

BASE = "https://Afnan02-cloud-env.hf.space"

print("Testing API...")

for task in ["easy", "medium", "hard"]:
    print(f"\n=== {task.upper()} ===")
    
    # Reset
    r = requests.post(f"{BASE}/reset", json={"difficulty": task})
    print(f"Reset status: {r.status_code}")
    
    if r.status_code != 200:
        print(f"Reset failed: {r.text}")
        continue
    
    # Step
    r = requests.post(f"{BASE}/step", json={"action": "restart service"})
    print(f"Step status: {r.status_code}")
    
    if r.status_code != 200:
        print(f"Step failed: {r.text}")
        continue
    
    data = r.json()
    reward = data.get("reward", -1)
    print(f"Reward: {reward}")
    
    # Check
    if 0.0 < reward < 1.0 and reward not in [0.0, 1.0]:
        print("✅ PASS")
    else:
        print(f"❌ FAIL - reward must be strictly between 0 and 1")

print("\nTest complete!")