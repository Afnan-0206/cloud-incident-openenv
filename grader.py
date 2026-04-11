from environment import CloudEnv
from typing import List, Dict, Any

def safe_reward(reward: float) -> float:
    """Ensure reward is strictly between 0 and 1, never exactly 0.0 or 1.0."""
    if reward is None:
        return 0.5
    try:
        val = float(reward)
        if val <= 0.0:
            return 0.01
        if val >= 1.0:
            return 0.99
        return round(max(0.01, min(0.99, val)), 4)
    except:
        return 0.5

def grade_scenario(env: CloudEnv, actions_str: List[str]) -> Dict[str, Any]:
    total_score = 0.0
    results = []
    
    for act_str in actions_str:
        if not act_str or not act_str.strip():
            continue
        
        try:
            action = env.parse_action(act_str)
            state, reward, done, info = env.step(action)
            
            # Normalize reward
            safe_r = safe_reward(reward)
            total_score += safe_r
            
            results.append({
                "action_str": act_str,
                "is_correct": safe_r > 0.5,
                "is_partial": 0.3 < safe_r <= 0.5,
                "score_change": safe_r,
                "feedback": "Action executed",
                "recommended_next": []
            })
            
            if done:
                break
                
        except Exception as e:
            results.append({
                "action_str": act_str,
                "is_correct": False,
                "is_partial": False,
                "score_change": 0.01,
                "feedback": f"Error: {str(e)}",
                "recommended_next": []
            })
            total_score += 0.01
    
    # Calculate final score
    num_results = len(results) if results else 1
    raw_avg = total_score / num_results
    final_score = safe_reward(raw_avg)
    
    state = env.state()
    
    return {
        "final_score": final_score,
        "step_results": results,
        "final_state": state.model_dump(),
        "final_verdict": "RESOLVED" if state.active_incidents == 0 else "PARTIAL",
        "recommendations": [],
        "friendly_rec": "",
        "root_cause": "Service outage"
    }