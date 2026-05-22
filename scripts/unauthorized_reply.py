#!/usr/bin/env python3
"""Check for unauthorized users in chat -1003992905794 and send warning once."""
import json
import os
import urllib.request
import urllib.parse

TOKEN = "8655190344:AAF8EzYVxfdnaQjaPt2ouLgufZJgNfpUJDE"
CHAT_ID = "-1003992905794"
OWNER_ID = 1233532242
STATE_FILE = "/root/.hermes/.warned_users.json"
API_BASE = f"https://api.telegram.org/bot{TOKEN}"

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return set(json.load(f))
    return set()

def save_state(warned):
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
    offset_file = "/root/.hermes/.last_update_id"
    offset = 0
    if os.path.exists(offset_file):
        with open(offset_file) as f:
            offset = int(f.read().strip() or 0)

    # Get updates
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
        chat_id = chat.get("id")
        if str(chat_id) != CHAT_ID:
            continue

        user = msg.get("from", {})
        user_id = user.get("id")
        if not user_id or user_id == OWNER_ID:
            continue

        if user_id not in warned:
            # Send warning
            api_call("sendMessage", {
                "chat_id": CHAT_ID,
                "text": "У вас нет доступа для общения со мной.",
                "reply_to_message_id": msg.get("message_id")
            })
            new_warned.add(user_id)
            print(f"Warned user {user_id}")

    if new_warned:
        warned.update(new_warned)
        save_state(warned)

    with open(offset_file, "w") as f:
        f.write(str(offset))

    if not new_warned:
        print("No new unauthorized users.")

if __name__ == "__main__":
    main()
