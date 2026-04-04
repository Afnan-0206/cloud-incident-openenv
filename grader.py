from environment import CloudEnv
from typing import List, Dict, Any

def grade_scenario(env: CloudEnv, actions_str: List[str]) -> Dict[str, Any]:
    """
    Evaluates a sequence of actions and provides step-by-step feedback.
    """
    total_score = 0.0
    results = []
    
    for act_str in actions_str:
        act_str = act_str.strip()
        if not act_str:
            continue
            
        try:
            action = env.parse_action(act_str)
            state, reward, done, info = env.step(action)
            total_score += reward
            results.append(info.get("step_result", {}))
            if done:
                break
        except Exception as e:
            results.append({
                "action_str": act_str,
                "is_correct": False,
                "is_partial": False,
                "score_change": -0.2,
                "feedback": f"System Error executing action."
            })
            total_score -= 0.2
            
    # Efficiency calculation (Reward perfect completion)
    if env.state().active_incidents == 0 and len(results) > 0:
        perfect = all(r.get("is_correct", False) for r in results)
        if perfect:
            total_score += 0.2 # Efficiency bonus
            
        # Ensure completion bounds
        if total_score < 0.5:
            total_score += 0.2

    # Clamp the score between 0.0 and 1.0 based on OpenEnv spec
    final_score = round(max(0.0, min(1.0, total_score)), 2)
    
    return {
        "final_score": final_score,
        "step_results": results,
        "final_state": env.state().model_dump()
    }