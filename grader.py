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
                "feedback": f"System execution error on action.",
                "recommended_next": []
            })
            total_score -= 0.2
            
    # Efficiency calculation (Reward perfect completion and optimal sequence)
    if env.state().active_incidents == 0 and len(results) > 0:
        perfect = all(r.get("is_correct", False) for r in results)
        if perfect:
            total_score += 0.2 # Ordered sequence bonus
            
        # Ensure completion bounds
        if total_score < 0.5:
            total_score += 0.2

    # Provide Final Verdict Status
    verdict = "FAILED"
    state = env.state()
    if state.active_incidents == 0:
        verdict = "RESOLVED"
    elif sum(1 for r in results if r.get("is_correct") or r.get("is_partial")) > 0:
        verdict = "PARTIAL"

    root_cause = "Service Outage: Gateway application crashed returning 502."
    if env.difficulty == "hard":
        root_cause = "Cascading Resource Exhaustion: CPU limits breached due to active memory leak."
    elif env.difficulty == "medium":
        root_cause = "Traffic Latency Load: Hardware CPU & Memory thresholds exceeded limits."

    # Extract final recommendations if scenario is not completely active
    last_recommendations = []
    if results and "recommended_next" in results[-1]:
        last_recommendations = results[-1]["recommended_next"]
        
    # Provide system fallback recommendations if last step fails to provide one
    if verdict != "RESOLVED" and not last_recommendations:
        if state.cpu > 80: last_recommendations.append("scale cpu")
        elif state.service_status != "healthy": last_recommendations.append("restart service")
        elif state.memory > 80: last_recommendations.append("clear memory")

    friendly_rec = ""
    if verdict != "RESOLVED" and last_recommendations:
        friendly_rec = f"Recommended: {' then '.join(last_recommendations)} to fully resolve the core issue."

    # Clamp the score between 0.01 and 0.99 based on OpenEnv spec
    final_score = round(max(0.01, min(0.99, total_score)), 2)
    
    return {
        "final_score": final_score,
        "step_results": results,
        "final_state": state.model_dump(),
        "final_verdict": verdict,
        "recommendations": last_recommendations,
        "friendly_rec": friendly_rec,
        "root_cause": root_cause
    }
