#!/usr/bin/env python3
"""Check for unauthorized users in a Telegram chat and send a one-time warning.

Tracks warned users in ~/.hermes/.warned_users.json to avoid spamming.
Only sends the warning once per user.

WARNING: If a Hermes gateway is already running on the same TELEGRAM_BOT_TOKEN,
this script will compete for getUpdates. Prefer gateway-level TELEGRAM_ALLOWED_USERS
when possible, and only use this script as a fallback for group chats.

Usage: Configure TOKEN, CHAT_ID, OWNER_ID below, then run via cron.
"""
import json
import os
import urllib.request
import urllib.parse

TOKEN = "<BOT_TOKEN>"
CHAT_ID = "<CHAT_ID>"
OWNER_ID = 0  # Replace with your numeric Telegram user ID
STATE_FILE = os.path.expanduser("~/.hermes/.warned_users.json")
OFFSET_FILE = os.path.expanduser("~/.hermes/.last_update_id")
API_BASE = f"https://api.telegram.org/bot{TOKEN}"
WARNING_TEXT = "У вас нет доступа для общения со мной."

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return set(json.load(f))
    return set()

def save_state(warned):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(list(warned), f)

def api_call(method, params=None):
    url = f"{API_BASE}/{method}"
    if params:
        data = urllib.parse.urlencode(params).encode()
        req = urllib.request.Request(url, data=data, method="POST")
    else:
        req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {"ok": False, "error": str(e)}

def main():
    warned = load_state()
    offset = 0
    if os.path.exists(OFFSET_FILE):
        with open(OFFSET_FILE) as f:
            offset = int(f.read().strip() or 0)

    result = api_call("getUpdates", {"offset": offset + 1 if offset else "", "limit": 100})
    if not result.get("ok"):
        print(f"getUpdates failed: {result}")
        return

    updates = result.get("result", [])
    new_warned = set()

    for update in updates:
        update_id = update.get("update_id", 0)
        if update_id > offset:
            offset = update_id

        msg = update.get("message") or update.get("edited_message")
        if not msg:
            continue

        chat = msg.get("chat", {})
        if str(chat.get("id")) != str(CHAT_ID):
            continue

        user = msg.get("from", {})
        user_id = user.get("id")
        if not user_id or user_id == OWNER_ID:
            continue

        if user_id not in warned:
            api_call("sendMessage", {
                "chat_id": CHAT_ID,
                "text": WARNING_TEXT,
                "reply_to_message_id": msg.get("message_id")
            })
            new_warned.add(user_id)
            print(f"Warned user {user_id}")

    if new_warned:
        warned.update(new_warned)
        save_state(warned)

    with open(OFFSET_FILE, "w") as f:
        f.write(str(offset))

    if not new_warned:
        print("No new unauthorized users.")

if __name__ == "__main__":
    main()
