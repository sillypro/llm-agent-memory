"""Single task run. Usage:
    python run.py --task boil --var 0 [--no-memory]
"""
import argparse
import scienceworld
from agent.llm import DeepSeekLLM
from agent.memory import Memory
from agent.react_agent import ReactAgent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", default="boil", help="Task name (default: boil)")
    parser.add_argument("--var", type=int, default=0, help="Task variation index")
    parser.add_argument("--max-steps", type=int, default=80)
    parser.add_argument("--no-memory", action="store_true", help="Disable memory module")
    parser.add_argument("--memory-file", default="memory_store/long_term.json")
    args = parser.parse_args()

    llm = DeepSeekLLM()

    memory = None if args.no_memory else Memory(
        short_term_size=10,
        memory_file=args.memory_file,
    )

    env = scienceworld.ScienceWorldEnv("")
    env.load(args.task, args.var, "")

    agent = ReactAgent(llm=llm, memory=memory, max_steps=args.max_steps)
    result = agent.run(env, args.task)

    env.close()
    print("\nFinal result:", result)


if __name__ == "__main__":
    main()
