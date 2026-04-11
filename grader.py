from environment import CloudEnv
from typing import List, Dict, Any


def grade_scenario(env: CloudEnv, actions_str: List[str]) -> Dict[str, Any]:
    total_score = 0.0
    results = []

    for act_str in actions_str:
        act_str = act_str.strip()
        if not act_str:
            continue
        try:
            action = env.parse_action(act_str)
            state, reward, done, info = env.step(action)
            # Never allow 0.0 or 1.0
            safe_r = max(0.05, min(0.95, reward)) if reward != 0.0 and reward != 1.0 else (0.15 if reward == 0.0 else 0.85)
            total_score += safe_r
            results.append(info.get("step_result", {}))
            if done:
                break
        except Exception:
            results.append({
                "action_str": act_str,
                "is_correct": False,
                "is_partial": False,
                "score_change": 0.15,
                "feedback": "Execution error.",
                "recommended_next": []
            })
            total_score += 0.15

    state = env.state()
    verdict = "FAILED"
    if state.active_incidents == 0:
        verdict = "RESOLVED"
    elif sum(1 for r in results if r.get("is_correct") or r.get("is_partial")) > 0:
        verdict = "PARTIAL"

    root_cause = "Service Outage: Gateway application crashed returning 502."
    if env.difficulty == "hard":
        root_cause = "Cascading Resource Exhaustion: CPU limits breached due to memory leak."
    elif env.difficulty == "medium":
        root_cause = "Traffic Latency Load: CPU & Memory thresholds exceeded."

    last_recommendations = []
    if results and "recommended_next" in results[-1]:
        last_recommendations = results[-1].get("recommended_next", [])

    if verdict != "RESOLVED" and not last_recommendations:
        if state.cpu > 80:
            last_recommendations.append("scale cpu")
        elif state.service_status != "healthy":
            last_recommendations.append("restart service")
        elif state.memory > 80:
            last_recommendations.append("clear memory")

    friendly_rec = ""
    if verdict != "RESOLVED" and last_recommendations:
        friendly_rec = f"Recommended: {' then '.join(last_recommendations)}"

    # Final score strictly between 0 and 1
    raw = total_score / max(len(results), 1)
    if raw <= 0.0:
        final_score = 0.15
    elif raw >= 1.0:
        final_score = 0.85
    else:
        final_score = round(max(0.05, min(0.95, raw)), 4)

    return {
        "final_score": final_score,
        "step_results": results,
        "final_state": state.model_dump(),
        "final_verdict": verdict,
        "recommendations": last_recommendations,
        "friendly_rec": friendly_rec,
        "root_cause": root_cause,
    }