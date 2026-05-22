"""Comparative experiment: with memory vs without memory.
Usage:
    python experiment.py
"""
import json
import os
import scienceworld
from agent.llm import DeepSeekLLM
from agent.memory import Memory
from agent.react_agent import ReactAgent

# Tasks and variations to test
EXPERIMENTS = [
    ("boil", 0),
    ("boil", 1),
    ("freeze", 0),
    ("freeze", 1),
    ("find-animal", 0),
    ("find-animal", 1),
    ("melt", 0),
    ("melt", 1),
]
MAX_STEPS = 80


def run_condition(llm, tasks, use_memory: bool, memory_file: str) -> list[dict]:
    results = []
    memory = Memory(short_term_size=10, memory_file=memory_file) if use_memory else None

    for task_name, var_idx in tasks:
        env = scienceworld.ScienceWorldEnv("")
        try:
            env.load(task_name, var_idx, "")
        except Exception as e:
            print(f"Skipping {task_name}:{var_idx} - {e}")
            env.close()
            continue

        agent = ReactAgent(llm=llm, memory=memory, max_steps=MAX_STEPS)
        result = agent.run(env, task_name)
        result["variation"] = var_idx
        results.append(result)
        env.close()

    return results


def print_table(no_mem_results, mem_results):
    print("\n" + "="*70)
    print(f"{'Task':<25} {'Var':>4} | {'No Memory':^18} | {'With Memory':^18}")
    print(f"{'':25} {'':>4} | {'Score':>6} {'Steps':>5} {'OK':>4} | {'Score':>6} {'Steps':>5} {'OK':>4}")
    print("-"*70)

    def find(results, task, var):
        for r in results:
            if r["task"] == task and r["variation"] == var:
                return r
        return None

    for task_name, var_idx in EXPERIMENTS:
        nm = find(no_mem_results, task_name, var_idx)
        wm = find(mem_results, task_name, var_idx)
        nm_str = f"{nm['score']:>6.1f} {nm['steps']:>5} {'✓' if nm['success'] else '✗':>4}" if nm else " N/A"
        wm_str = f"{wm['score']:>6.1f} {wm['steps']:>5} {'✓' if wm['success'] else '✗':>4}" if wm else " N/A"
        print(f"{task_name:<25} {var_idx:>4} | {nm_str} | {wm_str}")

    print("-"*70)
    nm_sr = sum(r["success"] for r in no_mem_results) / len(no_mem_results) * 100 if no_mem_results else 0
    wm_sr = sum(r["success"] for r in mem_results) / len(mem_results) * 100 if mem_results else 0
    print(f"{'Success Rate':<30} | {nm_sr:>16.1f}% | {wm_sr:>16.1f}%")
    print("="*70)


def main():
    llm = DeepSeekLLM()

    print("\n--- Running WITHOUT memory ---")
    no_mem_results = run_condition(llm, EXPERIMENTS, use_memory=False, memory_file=None)

    print("\n--- Running WITH memory ---")
    mem_results = run_condition(llm, EXPERIMENTS, use_memory=True, memory_file="memory_store/long_term.json")

    print_table(no_mem_results, mem_results)

    # Save results
    os.makedirs("results", exist_ok=True)
    with open("results/experiment_results.json", "w") as f:
        json.dump({"no_memory": no_mem_results, "with_memory": mem_results}, f, indent=2)
    print("\nResults saved to results/experiment_results.json")


if __name__ == "__main__":
    main()
