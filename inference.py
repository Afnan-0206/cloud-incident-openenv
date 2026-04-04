import requests

BASE_URL = "https://Afnan02-cloud-env.hf.space"

def run():
    print("[START] task=cloud env=cloud model=dummy")

    r = requests.post(f"{BASE_URL}/reset")
    data = r.json()

    total_reward = 0
    rewards = []

    for i in range(1, 6):
        action = {"action": "check server and restart"}
        r = requests.post(f"{BASE_URL}/step", json=action)
        data = r.json()

        reward = data["reward"]
        done = data["done"]

        rewards.append(reward)
        total_reward += reward

        print(f"[STEP] step={i} action=test reward={reward:.2f} done={str(done).lower()} error=null")

        if done:
            break

    score = min(total_reward / 5, 1.0)

    print(f"[END] success=true steps={i} score={score:.2f} rewards={','.join(map(str,rewards))}")

run()