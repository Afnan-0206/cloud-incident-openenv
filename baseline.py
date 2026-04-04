import os
import random
from environment import CloudEnv
from grader import grade_scenario

def run_random_baseline():
    """
    Simulates a baseline agent interacting with the environment using a 
    randomized simple policy and calculates the average score across 3 tasks.
    """
    print("\n" + "="*50)
    print("🚀 CloudOps Operator - Random/Simple Policy Baseline")
    print("="*50 + "\n")
    
    tasks = ["easy", "medium", "hard"]
    possible_actions = [
        "restart service",
        "scale cpu",
        "clear memory",
        "diagnose system"
    ]
    
    total_score = 0.0
    
    # We apply a static seed locally to ensure the randomization remains 
    # deterministic and reproducible across executions, as per requirements.
    random.seed(42)
    
    for diff in tasks:
        print(f"--------------------------------------------------")
        print(f"▶ RUNNING SCENARIO: {diff.upper()}")
        print(f"--------------------------------------------------")
        
        env = CloudEnv()
        env.reset(difficulty=diff)
        
        print(f"[*] Initial State: {env.state().model_dump()}")
        
        # Random simple policy generating 4 sequential actions
        sampled_actions = random.choices(possible_actions, k=4)
        
        print(f"[*] Agent executing random sequence: {sampled_actions}")
        
        result = grade_scenario(env, sampled_actions)
        
        for idx, step in enumerate(result['step_results']):
            icon = "✅" if step["is_correct"] else "⚠️" if step["is_partial"] else "❌"
            print(f"  Step {idx+1} | {step['action_str']: <15} -> {icon} | Score Mod: {step['score_change']:.2f}")
        
        print(f"\n[=] Final System State => {result['final_state']}")
        print(f"[⭐] SCENARIO SCORE: {result['final_score']:.2f} / 1.00\n")
        
        total_score += result['final_score']
        
    avg_score = total_score / len(tasks)
    print("="*50)
    print(f"🏆 AVERAGE SCORE ACROSS ALL 3 TASKS: {avg_score:.2f} / 1.00")
    print("="*50 + "\n")

if __name__ == "__main__":
    run_random_baseline()
