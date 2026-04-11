def safe(x):
    try:
        v = float(x)
    except:
        v = 0.5

    if v <= 0.0:
        v = 0.01
    if v >= 1.0:
        v = 0.99

    if v >= 0.995:
        v = 0.99
    if v <= 0.005:
        v = 0.01

    return round(v, 4)


def grade_scenario(env, actions_str):
    total = 0.0
    results = []

    for act_str in actions_str:
        if not act_str.strip():
            continue

        action = env.parse_action(act_str)
        state, reward, done, info = env.step(action)

        # 🔥 FORCE SAFE SCORE
        v_reward = safe(reward)

        results.append({
            "score": v_reward
        })

        total += v_reward

        if done:
            break

    # 🔥 FINAL SCORE SAFE
    if len(results) == 0:
        final_score = 0.5
    else:
        final_score = safe(total / len(results))

    return {
        "final_score": final_score,
        "step_results": results
    }