import requests

BASE_URL = "http://localhost:7860"

def reset():
    response = requests.post(f"{BASE_URL}/reset", json={"scenario": "easy"})
    return response.json()

def step(action):
    response = requests.post(f"{BASE_URL}/step", json=action)
    return response.json()