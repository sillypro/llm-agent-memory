import re
from .llm import DeepSeekLLM
from .memory import Memory, Episode


SYSTEM_PROMPT = """You are an agent navigating ScienceWorld, a text-based science simulation.
Your goal is to complete the given task by choosing actions from the valid actions list.

At each step, respond in this EXACT format:
Thought: <your reasoning about what to do next>
Action: <copy one action EXACTLY from the Valid Actions list>

CRITICAL RULES:
1. Your Action line MUST be copied VERBATIM from the Valid Actions list. Do NOT invent new actions.
2. "connect agent to X" is an ELECTRICAL connection, NOT movement. Use "go to [room]" to move.
3. "focus on [substance]" sets your scoring target — ONLY use it on the substance you want to change state. NEVER "focus on" a container, appliance, or room — large penalty. Wrong substance also causes large penalty.
4. Workflow for boil/freeze/melt tasks: FIND the substance → "focus on [substance]" → collect it into container → put container on heat/cold source → activate repeatedly.
5. To fill a cup: use "dunk cup into [container with liquid]" or "pour [source] into cup".
6. After placing cup on stove, keep choosing "activate stove" every turn to heat the substance until done.
7. Use the EXACT object name (e.g., "move cup containing water to stove", NOT "move cup to stove").
8. EXPLORATION: Check EVERY available room. Doors to adjacent rooms appear in the Valid Actions list as "open door to [room]". The bathroom is accessed from the KITCHEN — look for "open door to bathroom" when in the kitchen.
9. For boil tasks: water is often found in the BATHROOM TOILET. Use "dunk cup into toilet" to collect it.
10. Only pick up ONE cup. Having multiple identical items causes disambiguation errors.
11. CRITICAL: Only use "focus on [substance]" ONCE at the start. Do NOT re-focus after collecting the substance. Re-focusing changes the scoring target and breaks the task.
12. Heating takes ~15-20 stove activations. Keep choosing "activate stove" every single step until the task is done. Do NOT do anything else while waiting for the water to boil.
"""


def _parse_action(text: str) -> str | None:
    match = re.search(r"Action:\s*(.+)", text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


class ReactAgent:
    def __init__(self, llm: DeepSeekLLM, memory: Memory | None = None, max_steps: int = 30):
        self.llm = llm
        self.memory = memory
        self.max_steps = max_steps

    def run(self, env, task_name: str) -> dict:
        obs, info = env.reset()
        task_desc = info["taskDesc"]
        score = 0.0
        done = False
        history = []  # (action, obs, reward)
        consecutive_fails = 0
        last_action = None
        fail_streak = {}  # action -> consecutive fail count

        print(f"\n{'='*60}")
        print(f"Task: {task_name}")
        print(f"Description: {task_desc}")
        print(f"{'='*60}\n")

        for step in range(self.max_steps):
            if done:
                break

            valid_actions = info.get("valid", [])
            inventory = info.get("inv", "")
            look = info.get("look", obs)

            # Build prompt
            messages = self._build_messages(
                task_desc=task_desc,
                task_name=task_name,
                obs=look,
                inventory=inventory,
                valid_actions=valid_actions,
                history=history,
                consecutive_fails=consecutive_fails,
                fail_streak=fail_streak,
            )

            # LLM call
            response = self.llm.call(messages, temperature=0.5)
            action = _parse_action(response)

            if not action:
                action = valid_actions[0] if valid_actions else "look around"

            # Snap to closest valid action if needed
            action = self._snap_to_valid(action, valid_actions)

            print(f"[Step {step+1}] {response.strip()}")
            print(f"  -> Executing: {action}")

            # Execute
            prev_score = score
            obs, reward, done, info = env.step(action)
            # Auto-resolve disambiguation: always pick option 0
            if "Ambiguous request" in obs:
                print(f"  -> [Disambiguating: choosing 0]")
                obs, reward, done, info = env.step("0")
            score = info.get("score", prev_score + reward)
            score_delta = score - prev_score

            is_heating_action = action in ("activate stove", "activate oven", "activate bathtub", "activate freezer")

            # Classify result
            if score_delta > 0:
                result = "success"
                consecutive_fails = 0
                fail_streak[action] = 0
            elif not is_heating_action and (action == last_action or (obs and ("I'm not sure" in obs or "No known action" in obs)) or reward < 0 or score_delta < -1):
                result = "failed"
                consecutive_fails += 1
                fail_streak[action] = fail_streak.get(action, 0) + 1
                if self.memory:
                    self.memory.record_failure(task_name, action)
            else:
                result = "neutral"
                consecutive_fails = 0

            print(f"  -> Obs: {obs[:120]}  | reward={reward:+.1f} score={score:.1f}")

            # Update short-term memory
            if self.memory:
                self.memory.add(Episode(
                    task=task_name,
                    action=action,
                    result=result,
                    observation=obs,
                    score_delta=score_delta,
                ))

            history.append((action, obs, reward))
            last_action = action

            # Extract env facts
            if self.memory and score_delta > 0:
                self.memory.add_env_fact(f"In task '{task_name}': action '{action}' was effective.")

        # Record successful sequence if task completed
        final_score = info.get("score", score)
        success = done and final_score > 0
        if success and self.memory:
            successful_actions = [h[0] for h in history if h[2] > 0]
            if successful_actions:
                self.memory.record_success(task_name, successful_actions)
            self.memory.save()

        print(f"\nResult: {'SUCCESS' if success else 'FAILED'} | Final score: {final_score:.1f} | Steps: {len(history)}")
        return {
            "task": task_name,
            "success": success,
            "score": final_score,
            "steps": len(history),
        }

    def _build_messages(self, task_desc, task_name, obs, inventory, valid_actions,
                        history, consecutive_fails, fail_streak) -> list[dict]:
        # Memory context
        memory_ctx = ""
        if self.memory:
            short_ctx = self.memory.get_short_term_context()
            long_ctx = self.memory.retrieve(task_name, obs)
            memory_ctx = f"\n[Recent History]\n{short_ctx}\n\n[Past Experience]\n{long_ctx}\n"

        # Error recovery hint
        recovery_hint = ""
        if consecutive_fails >= 2:
            stuck_actions = [a for a, c in fail_streak.items() if c >= 2]
            recovery_hint = (
                f"\n[WARNING] You have failed {consecutive_fails} steps in a row. "
                f"Actions that keep failing: {stuck_actions}. "
                "Think differently — explore other rooms, use different objects, or reconsider the approach."
            )

        # Recent trajectory (last 5 steps)
        traj_lines = []
        for action, obs_r, reward in history[-5:]:
            traj_lines.append(f"  Action: {action} | Reward: {reward:+.1f}")
        traj = "\n".join(traj_lines) if traj_lines else "  (none yet)"

        user_content = f"""Task: {task_desc}

Current Observation:
{obs}

Inventory: {inventory or 'empty'}

=== VALID ACTIONS (you MUST pick from this list) ===
{chr(10).join(valid_actions)}
=== END OF VALID ACTIONS ===

Recent Trajectory:
{traj}
{memory_ctx}{recovery_hint}

Pick one action EXACTLY as written above."""

        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

    def _snap_to_valid(self, action: str, valid_actions: list[str]) -> str:
        if not valid_actions:
            return action
        action_lower = action.lower().strip()
        # Exact match (case-insensitive)
        for va in valid_actions:
            if va.lower() == action_lower:
                return va
        # Long prefix match (at least 20 chars must match)
        if len(action_lower) >= 20:
            for va in valid_actions:
                if va.lower().startswith(action_lower[:20]):
                    return va
        # Default: pass through as-is (env rejects gracefully)
        return action
