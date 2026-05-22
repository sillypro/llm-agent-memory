import json
import os
from collections import deque
from dataclasses import dataclass, field, asdict


@dataclass
class Episode:
    task: str
    action: str
    result: str  # "success" | "failed" | "neutral"
    observation: str
    score_delta: float = 0.0


@dataclass
class LongTermMemory:
    # task -> list of successful action sequences
    successful_sequences: dict = field(default_factory=dict)
    # task -> set of actions that repeatedly failed
    failed_actions: dict = field(default_factory=dict)
    # general environment facts (room->objects mapping etc.)
    env_facts: list = field(default_factory=list)
    # cross-task general knowledge applicable to any task
    cross_task_knowledge: list = field(default_factory=list)


class Memory:
    def __init__(self, short_term_size: int = 10, memory_file: str = None):
        self.short_term: deque[Episode] = deque(maxlen=short_term_size)
        self.long_term = LongTermMemory()
        self.memory_file = memory_file
        if memory_file and os.path.exists(memory_file):
            self._load(memory_file)

    # --- short-term ---

    def add(self, episode: Episode):
        self.short_term.append(episode)

    def get_short_term_context(self) -> str:
        if not self.short_term:
            return "No recent history."
        lines = []
        for i, ep in enumerate(self.short_term):
            lines.append(f"Step {i+1}: Action='{ep.action}' -> {ep.result} (score_delta={ep.score_delta:+.1f})")
            if ep.result == "failed":
                lines[-1] += f" [obs: {ep.observation[:80]}]"
        return "\n".join(lines)

    # --- long-term ---

    def record_success(self, task: str, actions: list[str]):
        if task not in self.long_term.successful_sequences:
            self.long_term.successful_sequences[task] = []
        seq = self.long_term.successful_sequences[task]
        if actions not in seq:
            seq.append(actions)
            if len(seq) > 5:  # keep top 5 sequences per task
                seq.pop(0)

    def record_failure(self, task: str, action: str):
        if task not in self.long_term.failed_actions:
            self.long_term.failed_actions[task] = {}
        counts = self.long_term.failed_actions[task]
        counts[action] = counts.get(action, 0) + 1

    def add_env_fact(self, fact: str):
        if fact not in self.long_term.env_facts:
            self.long_term.env_facts.append(fact)

    def add_cross_task_knowledge(self, fact: str):
        if fact not in self.long_term.cross_task_knowledge:
            self.long_term.cross_task_knowledge.append(fact)

    def retrieve(self, task: str, current_obs: str) -> str:
        """Return relevant long-term memory as a string to inject into prompt."""
        parts = []

        # Successful sequences for this task
        seqs = self.long_term.successful_sequences.get(task, [])
        if seqs:
            parts.append(f"Past successful action sequences for '{task}':")
            for seq in seqs[-2:]:  # show at most 2
                parts.append("  " + " -> ".join(seq))

        # Failed actions to avoid
        fails = self.long_term.failed_actions.get(task, {})
        repeated_fails = [a for a, c in fails.items() if c >= 2]
        if repeated_fails:
            parts.append(f"Actions that repeatedly failed for '{task}': {repeated_fails}")

        # Env facts relevant to current observation (keyword match)
        obs_words = set(current_obs.lower().split())
        relevant_facts = [f for f in self.long_term.env_facts
                          if any(w in f.lower() for w in obs_words)]
        if relevant_facts:
            parts.append("Relevant environment knowledge:")
            for f in relevant_facts[:3]:
                parts.append(f"  - {f}")

        # Cross-task general knowledge (always included, capped at 3)
        if self.long_term.cross_task_knowledge:
            parts.append("General cross-task knowledge:")
            for f in self.long_term.cross_task_knowledge[:3]:
                parts.append(f"  - {f}")

        return "\n".join(parts) if parts else "No relevant past experience."

    # --- persistence ---

    def save(self):
        if not self.memory_file:
            return
        data = {
            "successful_sequences": self.long_term.successful_sequences,
            "failed_actions": self.long_term.failed_actions,
            "env_facts": self.long_term.env_facts,
            "cross_task_knowledge": self.long_term.cross_task_knowledge,
        }
        os.makedirs(os.path.dirname(self.memory_file), exist_ok=True)
        with open(self.memory_file, "w") as f:
            json.dump(data, f, indent=2)

    def _load(self, path: str):
        with open(path) as f:
            data = json.load(f)
        self.long_term.successful_sequences = data.get("successful_sequences", {})
        self.long_term.failed_actions = data.get("failed_actions", {})
        self.long_term.env_facts = data.get("env_facts", [])
        self.long_term.cross_task_knowledge = data.get("cross_task_knowledge", [])
