from environment import CloudEnv
from typing import List, Dict, Any

def safe_reward(reward):
    """FORCE score to strictly (0,1) range. NEVER 0.0 or 1.0."""
    if reward is None:
        return 0.01
    try:
        val = float(reward)
        if val <= 0.0:
            return 0.01
        if val >= 1.0:
            return 0.99
        return round(max(0.01, min(0.99, val)), 4)
    except:
        return 0.01

def grade_scenario(env: CloudEnv, actions_str: List[str]) -> Dict[str, Any]:
    total_score = 0.0
    results = []

    for act_str in actions_str:
        if not act_str.strip():
            continue
        try:
            action = env.parse_action(act_str)
            state, reward, done, info = env.step(action)
            # FORCE normalization
            safe_r = safe_reward(reward)
            total_score += safe_r
            results.append(info.get("step_result", {}))
            if done:
                break
        except Exception:
            results.append({
                "action_str": act_str,
                "is_correct": False,
                "is_partial": False,
                "score_change": 0.01,
                "feedback": "Error",
                "recommended_next": []
            })
            total_score += 0.01

    state = env.state()
    
    # Calculate final score - FORCE into (0,1) range
    raw_avg = total_score / max(len(results), 1)
    final_score = safe_reward(raw_avg)

    return {
        "final_score": final_score,  # This is checked by OpenEnv
        "step_results": results,
        "final_state": state.model_dump(),
        "final_verdict": "RESOLVED" if state.active_incidents == 0 else "PARTIAL",
        "recommendations": [],
        "friendly_rec": "",
        "root_cause": "Service outage",
    }