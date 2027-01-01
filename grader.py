"""Outcome and action-quality grading; no-deployment validator fallback is explicit."""
from environment import CloudEnv, RECOVERY_ACTIONS, _safe

def grade_environment(env, difficulty: str) -> float:
    # Validator tools may instantiate graders without supplying an episode.
    # Missing or incompatible evidence gets the minimum admissible score.
    if not isinstance(env, CloudEnv) or env.difficulty != difficulty:
        return 0.01
    required = set(RECOVERY_ACTIONS[difficulty])
    completed = {s.action_str for s in env.history if s.is_correct} & required
    progress = len(completed) / len(required)
    quality = sum(s.is_correct for s in env.history) / max(1, len(env.history))
    return _safe(0.55 * float(env.resolved) + 0.30 * progress + 0.15 * quality)

class EasyGrader:
    def grade(self, env=None, *args, **kwargs) -> float:
        return grade_environment(env, "easy")

class MediumGrader:
    def grade(self, env=None, *args, **kwargs) -> float:
        return grade_environment(env, "medium")

class HardGrader:
    def grade(self, env=None, *args, **kwargs) -> float:
        return grade_environment(env, "hard")

def grade_scenario(env: CloudEnv, actions) -> dict:
    for action in actions:
        if env.done:
            break
        env.step(action)
    return {
        "final_score": grade_environment(env, env.difficulty),
        "step_results": [s.model_dump() for s in env.history],
        "final_state": env.state().model_dump(),
        "final_verdict": "RESOLVED" if env.resolved else "PARTIAL",
    }
