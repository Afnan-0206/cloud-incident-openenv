"""Local contract and recovery tests. Run: python -m unittest test_api"""
import math
import unittest
from fastapi.testclient import TestClient
from app import app
from server.app import app as server_app
from environment import CloudEnv, RECOVERY_ACTIONS
from grader import EasyGrader, MediumGrader, HardGrader, grade_scenario

class SimulationTests(unittest.TestCase):
    def safe(self, value):
        self.assertIs(type(value), float)
        self.assertTrue(math.isfinite(value) and 0 < value < 1)

    def test_recovery_and_http_parity(self):
        for difficulty, grader in zip(RECOVERY_ACTIONS, (EasyGrader(), MediumGrader(), HardGrader())):
            for entry in (app, server_app):
                with self.subTest(difficulty=difficulty, entry=entry):
                    local = CloudEnv()
                    with TestClient(entry) as client:
                        reset = local.reset(difficulty)
                        remote = client.post("/reset", json={"difficulty":difficulty}).json()
                        self.assertEqual(remote, {**reset, "state":local.state().model_dump()})
                        self.safe(remote["reward"])
                        actions = client.get("/simulate_agent", params={"difficulty":difficulty}).json()["actions"]
                        for action in actions:
                            state, reward, done, info = local.step(action)
                            remote = client.post("/step", json={"action":action}).json()
                            self.safe(reward)
                            self.assertEqual(remote, {"state":state.model_dump(), "reward":reward, "done":done,
                                                      "info":{**info, "score_change":reward}})
                        self.assertTrue(local.resolved and done)
                        self.safe(grader.grade(local))
                        bad = CloudEnv(); bad.reset(difficulty)
                        for _ in range(bad.max_steps):
                            bad.step("xxx")
                        self.assertGreater(grader.grade(local), grader.grade(bad))
                        self.assertGreater(grader.grade(local), grader.grade(None))
                        self.safe(grader.grade(None))

    def test_repeated_out_of_order_and_terminal(self):
        env = CloudEnv(); env.reset("hard")
        before = env.state()
        s,r,done,_ = env.step("restart service")
        self.assertEqual(s,before)
        self.assertFalse(done); self.safe(r)
        env.step("diagnose")
        s,r,_,info = env.step("diagnose")
        self.assertFalse(info["step_result"]["is_correct"])
        for _ in range(7):
            env.step("unknown")
        self.assertTrue(env.done)
        before = env.state(); history = list(env.history)
        env.step("scale cpu")
        self.assertEqual(env.state(),before)
        self.assertEqual(env.history,history)
        self.assertEqual(env.step_count,10)
        self.assertFalse(env.resolved)

    def test_evaluation_isolated_and_validated(self):
        with TestClient(app) as client:
            client.post("/reset",json={"difficulty":"hard"})
            before=client.get("/state").json()
            response=client.post("/evaluate",json={"difficulty":"medium","actions":list(RECOVERY_ACTIONS["medium"])}).json()
            self.assertEqual(response["final_verdict"],"RESOLVED")
            self.safe(response["final_score"])
            self.assertEqual(client.get("/state").json(),before)
            fail=client.post("/evaluate",json={"difficulty":"easy","actions":[]}).json()
            self.assertEqual(fail["final_verdict"],"PARTIAL")
            self.safe(fail["final_score"])
            self.assertEqual(client.post("/reset",json={"difficulty":"impossible"}).status_code,400)
            self.assertEqual(client.post("/step",json={}).status_code,400)
            self.assertEqual(client.post("/evaluate",json={"actions":"restart service"}).status_code,400)

if __name__ == "__main__":
    unittest.main()
