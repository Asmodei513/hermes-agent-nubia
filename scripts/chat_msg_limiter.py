#!/usr/bin/env python3
"""Chat message limiter: tracks how many times the bot has responded to each user in group chats.
Limit: 10 messages per user."""
import json
import os

COUNTS_FILE = "/root/.hermes/.chat_msg_counts.json"
OWNER_ID = 1233532242
LIMIT = 10


def load_counts():
    if os.path.exists(COUNTS_FILE):
        with open(COUNTS_FILE, "r") as f:
            return json.load(f)
    return {}


def save_counts(counts):
    with open(COUNTS_FILE, "w") as f:
        json.dump(counts, f, indent=2)


def can_reply(user_id: int, chat_id: int) -> bool:
    """Check if bot can reply to this user in this chat."""
    # Owner always allowed
    if user_id == OWNER_ID:
        return True

    # Only apply limit in group chats (negative chat IDs)
    if chat_id > 0:
        # DM - only owner allowed
        return user_id == OWNER_ID

    counts = load_counts()
    key = f"{chat_id}:{user_id}"
    current = counts.get(key, 0)
    return current < LIMIT


def record_reply(user_id: int, chat_id: int):
    """Record that bot replied to this user in this chat."""
    if user_id == OWNER_ID:
        return
    if chat_id > 0:
        return  # Don't count DMs

    counts = load_counts()
    key = f"{chat_id}:{user_id}"
    counts[key] = counts.get(key, 0) + 1
    save_counts(counts)


def get_remaining(user_id: int, chat_id: int) -> int:
    """Get remaining messages for this user in this chat."""
    if user_id == OWNER_ID:
        return -1  # Unlimited
    counts = load_counts()
    key = f"{chat_id}:{user_id}"
    current = counts.get(key, 0)
    return max(0, LIMIT - current)


def reset_user(user_id: int, chat_id: int = None):
    """Reset counter for a user. If chat_id is None, reset across all chats."""
    counts = load_counts()
    if chat_id is None:
        keys_to_remove = [k for k in counts if k.endswith(f":{user_id}")]
    else:
        keys_to_remove = [f"{chat_id}:{user_id}"]
    for k in keys_to_remove:
        counts.pop(k, None)
    save_counts(counts)


if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    user_id = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    chat_id = int(sys.argv[3]) if len(sys.argv) > 3 else 0

    if cmd == "check":
        ok = can_reply(user_id, chat_id)
        rem = get_remaining(user_id, chat_id)
        print(f"can_reply={ok}, remaining={rem}")
    elif cmd == "record":
        record_reply(user_id, chat_id)
        print("Recorded.")
    elif cmd == "reset":
        reset_user(user_id, chat_id if chat_id else None)
        print("Reset.")
