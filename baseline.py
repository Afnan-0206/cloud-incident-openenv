import os
from environment import CloudEnv
from grader import grade_scenario

def run_agent_baseline():
    """
    Simulates a baseline agent interacting with the environment programmatically.
    """
    print("\n" + "="*50)
    print("🚀 CloudOps Operator Baseline Evaluation")
    print("="*50 + "\n")
    
    # Dummy API key check to simulate real integration
    api_key = os.environ.get("OPENENV_API_KEY", "LOCAL_TEST_KEY_NOT_SET")
    print(f"[*] Detected Runtime Key: {api_key[:8]}...\n")
    
    scenarios = {
        "easy": ["restart service"],
        "medium": ["scale cpu", "clear memory"],
        "hard": ["diagnose", "scale cpu", "restart service", "clear memory"]
    }
    
    for diff, actions in scenarios.items():
        print(f"--------------------------------------------------")
        print(f"▶ RUNNING SCENARIO: {diff.upper()}")
        print(f"--------------------------------------------------")
        
        env = CloudEnv()
        env.reset(difficulty=diff)
        
        print(f"[*] Initial State: {env.state().model_dump()}")
        print(f"[*] Agent executing sequence: {actions}")
        
        result = grade_scenario(env, actions)
        
        for idx, step in enumerate(result['step_results']):
            icon = "✅" if step["is_correct"] else "⚠️" if step["is_partial"] else "❌"
            print(f"  Step {idx+1} | {step['action_str']: <15} -> {icon} | Score Mod: {step['score_change']:.2f} | Feedback: {step['feedback']}")
        
        print(f"\n[=] Final System State => {result['final_state']}")
        print(f"[⭐] SCENARIO SCORE: {result['final_score']:.2f} / 1.00\n")

if __name__ == "__main__":
    run_agent_baseline()
