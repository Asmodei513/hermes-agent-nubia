#!/usr/bin/env python3
"""Queue-based skill evolution with rate limit handling."""
import os
import subprocess
import sys
import time

SKILLS = [
    "github-code-review",
    "github-issues", 
    "github-pr-workflow",
    "systematic-debugging",
    "test-driven-development",
    "writing-plans",
    "requesting-code-review",
]

STATE_FILE = "/root/.hermes/.evolve_queue_state"
EVOLVE_REPO = "/root/github-upgrade/hermes-agent-self-evolution"

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return int(f.read().strip() or 0)
    return 0

def save_state(idx):
    with open(STATE_FILE, "w") as f:
        f.write(str(idx))

def main():
    idx = load_state()
    if idx >= len(SKILLS):
        print("All skills evolved. Queue complete.")
        save_state(0)
        return

    skill = SKILLS[idx]
    print(f"Attempting to evolve skill: {skill} ({idx+1}/{len(SKILLS)})")

    env = os.environ.copy()
    env["OPENAI_API_KEY"] = "sk-VXaiyohhOdjavW0MQnBx7ctTho74qUq1Z15FGbCKyEJHtxxP1kzNwiuljcFj8pTx"
    env["OPENAI_BASE_URL"] = "https://opencode.ai/zen/go/v1"
    env["HERMES_AGENT_REPO"] = "/usr/local/lib/hermes-agent"

    cmd = [
        sys.executable, "-m", "evolution.skills.evolve_skill",
        "--skill", skill,
        "--iterations", "3",
        "--eval-source", "sessiondb",
        "--optimizer-model", "openai/qwen3-next:80b",
        "--eval-model", "openai/qwen3-next:80b",
    ]

    try:
        result = subprocess.run(
            cmd, cwd=EVOLVE_REPO, env=env,
            capture_output=True, text=True, timeout=300
        )
        output = result.stdout + result.stderr

        if "429" in output or "RateLimit" in output:
            print(f"Rate limit hit for {skill}. Will retry next cycle.")
            return

        if result.returncode == 0:
            print(f"Successfully evolved: {skill}")
            save_state(idx + 1)
        else:
            print(f"Evolution failed for {skill}:")
            print(output[-1000:])
    except subprocess.TimeoutExpired:
        print(f"Timeout evolving {skill}. Will retry next cycle.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
