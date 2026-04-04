import random

class CloudEnv:
    def __init__(self):
        self.state = {}
        self.reset()

    def reset(self):
        self.state = {
            "cpu": random.randint(50, 100),
            "memory": random.randint(50, 100),
            "service_status": random.choice(["healthy", "down"])
        }
        return self.state

    def step(self, action):
        reward = 0

        if action == "restart_service" and self.state["service_status"] == "down":
            self.state["service_status"] = "healthy"
            reward += 1

        elif action == "scale_up" and self.state["cpu"] > 80:
            self.state["cpu"] -= 30
            reward += 0.5

        else:
            reward -= 0.2

        done = self.state["service_status"] == "healthy" and self.state["cpu"] < 70

        return self.state, reward, done, {}