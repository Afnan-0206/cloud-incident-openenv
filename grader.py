def grade_scenario(env: CloudEnv, actions_str: List[str]) -> Dict[str, Any]:
    total_v_score = 0.0
    results = []
    
    for act_str in actions_str:
        if not act_str.strip():
            continue
        
        action = env.parse_action(act_str)
        state, api_reward, done, info = env.step(action)
        
        v_reward = info["step_result"]["score_change"]
        
        # 🔥 Clamp step reward
        v_reward = max(0.01, min(0.99, v_reward))
        info["step_result"]["score_change"] = v_reward
        
        total_v_score += v_reward
        results.append(info["step_result"])
        
        if done:
            break
    
    # 🔥 Normalize + clamp final score
    normalized_score = total_v_score / 24.0
    final_score = max(0.01, min(0.99, normalized_score))

    state = env.state()

    return {
        "final_score": final_score,
        "step_results": results,
        "final_verdict": "RESOLVED" if state.active_incidents == 0 else "FAILED",
        "root_cause": "Resolved via Antigravity Protocol"
    }