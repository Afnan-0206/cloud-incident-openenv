"""Offline inference tests. Run: python -m unittest test_inference_local"""
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from inference import run_task
from environment import RECOVERY_ACTIONS

class InferenceTests(unittest.TestCase):
    def test_baseline_reports_real_episode(self):
        with patch.dict("os.environ", {}, clear=True):
            for task, actions in RECOVERY_ACTIONS.items():
                out = io.StringIO()
                with redirect_stdout(out):
                    run_task(task)
                lines = out.getvalue().splitlines()
                self.assertEqual(len(lines), 2 + len(actions))
                self.assertIn(f"success=true steps={len(actions)} rewards=0.99", lines[-1])

    def test_bad_response_never_claims_success(self):
        out=io.StringIO()
        with patch("inference.llm_action", return_value="wrong"), redirect_stdout(out):
            run_task("hard")
        self.assertIn("success=false steps=10 rewards=0.01", out.getvalue().splitlines()[-1])

if __name__ == "__main__":
    unittest.main()
