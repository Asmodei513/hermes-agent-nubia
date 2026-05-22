#!/usr/bin/env python3
"""Collect chat user stats (name, ID, last message, time) and send as Markdown table.

Configure TOKEN, TARGET_CHAT, and CHATS_TO_MONITOR below.
"""
import json
import os
import urllib.request
import urllib.parse
from datetime import datetime

TOKEN = "<BOT_TOKEN>"
TARGET_CHAT = "<CHAT_ID>"
CHATS_TO_MONITOR = ["<CHAT_ID_1>", "<CHAT_ID_2>"]
STATE_FILE = os.path.expanduser("~/.hermes/.chat_stats.json")
OFFSET_FILE = os.path.expanduser("~/.hermes/.stats_offset")
API_BASE = f"https://api.telegram.org/bot{TOKEN}"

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

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def update_from_messages(state):
    offset = 0
    if os.path.exists(OFFSET_FILE):
        with open(OFFSET_FILE) as f:
            offset = int(f.read().strip() or 0)

    result = api_call("getUpdates", {"offset": offset + 1 if offset else "", "limit": 100})
    if not result.get("ok"):
        print(f"getUpdates failed: {result}")
        return state, offset

    updates = result.get("result", [])
    new_offset = offset

    for update in updates:
        uid = update.get("update_id", 0)
        if uid > new_offset:
            new_offset = uid

        msg = update.get("message") or update.get("edited_message")
        if not msg:
            continue

        chat = msg.get("chat", {})
        chat_id = str(chat.get("id", ""))
        if chat_id not in CHATS_TO_MONITOR:
            continue

        user = msg.get("from", {})
        user_id = str(user.get("id", ""))
        if not user_id:
            continue

        name = user.get("username") or f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
        text = msg.get("text", "[media or other]")
        time = datetime.fromtimestamp(msg.get("date", 0)).strftime("%Y-%m-%d %H:%M:%S")

        state[user_id] = {
            "name": name or "Unknown",
            "id": user_id,
            "last_message": text[:100],
            "time": time,
            "chat": chat_id
        }

    with open(OFFSET_FILE, "w") as f:
        f.write(str(new_offset))

    return state, new_offset

def send_table(state):
    if not state:
        api_call("sendMessage", {"chat_id": TARGET_CHAT, "text": "Статистика пуста."})
        return

    lines = ["📊 Статистика пользователей:", ""]
    lines.append("```")
    lines.append(f"{'Имя':<20} | {'ID':<12} | {'Последнее сообщение':<40} | {'Время':<16}")
    lines.append("-" * 100)
    for u in state.values():
        name = u["name"][:18]
        uid = u["id"][:10]
        msg = u["last_message"][:38]
        t = u["time"][:14]
        lines.append(f"{name:<20} | {uid:<12} | {msg:<40} | {t:<16}")
    lines.append("```")

    text = "\n".join(lines)
    api_call("sendMessage", {"chat_id": TARGET_CHAT, "text": text, "parse_mode": "Markdown"})

def main():
    state = load_state()
    state, _ = update_from_messages(state)
    save_state(state)
    send_table(state)
    print(f"Stats collected for {len(state)} users. Sent to {TARGET_CHAT}")

if __name__ == "__main__":
    main()
