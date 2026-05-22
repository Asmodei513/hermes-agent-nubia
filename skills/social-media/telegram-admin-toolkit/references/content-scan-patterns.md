# Content Scan Patterns — Telegram Moderation

Reference regex patterns and probe queries for the automated malicious-content filter cron job.

## Scan targets

| Category | Regex | Example match |
|----------|-------|---------------|
| Bitcoin (Legacy) | `\b[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b` | `1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa` |
| Bitcoin (Bech32) | `\bbc1[a-z0-9]{39,59}\b` | `bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh` |
| Ethereum | `\b0x[a-fA-F0-9]{40}\b` | `0x71C7656EC7ab88b098defB751B7401B5f6d8976F` |
| Suspicious TLDs | `https?://[^\s\"]+\.(ir\|xyz\|onion)(?:/[^\s\"]*)?` | `http://example.ir/page` |
| Executables | `\b[^\s\"]+\.(exe\|bat\|sh)\b` | `payload.exe`, `run.sh` |
| Phishing shorteners | `https?://(bit\.ly\|tinyurl\|t\.co\|short\.link\|is\.gd\|cutt\.ly\|ow\.ly)/[^\s\"]+` | `https://bit.ly/3xAbCd` |
| IPv4 addresses | `\b(?:25[0-5]\|2[0-4][0-9]\|[01]?[0-9][0-9]?)\.(?:25[0-5]\|2[0-4][0-9]\|[01]?[0-9][0-9]?)\.(?:25[0-5]\|2[0-4][0-9]\|[01]?[0-9][0-9]?)\.(?:25[0-5]\|2[0-4][0-9]\|[01]?[0-9][0-9]?)\b` | `192.0.2.1` |

## Pitfall: Hermes DB message_id retrieval

`platform_message_id` in `~/.hermes/state.db` → `messages` table is often **NULL** for Telegram messages. The Hermes gateway consumes the `getUpdates` stream, so calling `getUpdates` from a parallel script usually returns an empty list.

**Workarounds:**
- Parse `~/.hermes/logs/gateway.log` to extract the raw `msg='...'` preview and correlate by timestamp.
- If the bot receives the message itself (e.g., via a webhook or secondary bot), capture `message_id` from the raw `Update` before deletion.
- For cron scans that run after the fact, rely on text pattern matching in logs/DB rather than precise message_id deletion.

## Pitfall: IPv4 false positives in gateway logs

The IP regex will match Telegram's own fallback IPs (`149.154.166.110`, etc.) in `agent.log` and `gateway.log`. These are benign infrastructure addresses. Exclude log files that contain `gateway.platforms.telegram` or `Auto-discovered Telegram fallback IPs` from IP-based alerts, or run the IP pattern only on user message content, not on raw log lines.

## Cron workflow: scan + delete

When running as a cron job that must **delete** matched messages immediately, follow this sequence:

### 1. Verify admin rights first
Before attempting any deletion, confirm the bot is an administrator with `can_delete_messages: true` in every target chat. See the main `SKILL.md` → "Verification checklist" for the exact API call.

### 2. Check unconsumed Telegram updates
Even though the Hermes gateway consumes `getUpdates`, calling `getUpdates` directly from the cron script may still retrieve unconsumed messages (especially if the bot is secondary or the gateway is offline). Always poll first:

```bash
TOKEN="<BOT_TOKEN>"
OFFSET=$(curl -s "https://api.telegram.org/bot${TOKEN}/getUpdates?limit=1" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['result'][0]['update_id']+1 if d.get('result') else '')")
if [ -n "$OFFSET" ]; then
    curl -s "https://api.telegram.org/bot${TOKEN}/getUpdates?offset=${OFFSET}&limit=100" | python3 -m json.tool
fi
```

For each pending `message` object, run the same pattern checks on `message.text` or `message.caption`. If a match is found, delete via `message.message_id` and `message.chat.id`.

### 3. Fall back to local DB + gateway log
If `getUpdates` returns nothing, scan `~/.hermes/state.db` and `~/.hermes/logs/gateway.log` using the script below. Because `platform_message_id` is usually NULL, local-only scans can **report** but often cannot **delete**.

## One-shot scan script

```python
#!/usr/bin/env python3
"""Scan Hermes DB and gateway log for malicious patterns.
For a full cron workflow that also deletes, see the "Cron workflow: scan + delete"
section above — this script is the local-only fallback after getUpdates has been polled."""
import re
import sqlite3
import os

DB_PATH = os.path.expanduser("~/.hermes/state.db")
LOG_PATH = os.path.expanduser("~/.hermes/logs/gateway.log")

PATTERNS = {
    "btc_legacy": re.compile(r"\b[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b"),
    "btc_bech32": re.compile(r"\bbc1[a-z0-9]{39,59}\b"),
    "eth": re.compile(r"\b0x[a-fA-F0-9]{40}\b"),
    "susp_domain": re.compile(r"https?://[^\s\"]+\.(ir|xyz|onion)(?:/[^\s\"]*)?", re.I),
    "executable": re.compile(r"\b[^\s\"]+\.(exe|bat|sh)\b", re.I),
    "phishing": re.compile(r"https?://(bit\.ly|tinyurl|t\.co|short\.link|is\.gd|cutt\.ly|ow\.ly)/[^\s\"]+", re.I),
    # Only run this on user message content, not raw gateway log lines, to avoid matching Telegram's own fallback IPs.
    "ip": re.compile(r"\b(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"),
}

def scan_db(limit=200):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        'SELECT id, session_id, content, platform_message_id FROM messages '
        'WHERE role="user" AND content IS NOT NULL ORDER BY timestamp DESC LIMIT ?',
        (limit,),
    )
    matches = []
    for row in cursor.fetchall():
        msg_id, session_id, content, platform_msg_id = row
        if not content:
            continue
        found = {name: pat.findall(content) for name, pat in PATTERNS.items()}
        if any(found.values()):
            matches.append({
                "source": "db",
                "msg_id": msg_id,
                "session_id": session_id,
                "platform_message_id": platform_msg_id,
                "preview": content[:200],
                "matches": {k: v for k, v in found.items() if v},
            })
    conn.close()
    return matches

def scan_log(lines=200):
    matches = []
    if not os.path.exists(LOG_PATH):
        return matches
    with open(LOG_PATH, "r", errors="ignore") as fh:
        log_lines = fh.readlines()[-lines:]
    for line in log_lines:
        m = re.search(r"msg='([^']+)'", line)
        if not m:
            continue
        text = m.group(1)
        found = {name: pat.findall(text) for name, pat in PATTERNS.items()}
        if any(found.values()):
            matches.append({
                "source": "gateway_log",
                "line_preview": line[:200].strip(),
                "matches": {k: v for k, v in found.items() if v},
            })
    return matches

if __name__ == "__main__":
    db_matches = scan_db()
    log_matches = scan_log()
    for m in db_matches + log_matches:
        print(m)
```

## Deletion via Bot API (when message_id is known)

```bash
TOKEN="<BOT_TOKEN>"
CHAT_ID="<CHAT_ID>"
MSG_ID="<MESSAGE_ID>"

curl -s -X POST "https://api.telegram.org/bot$TOKEN/deleteMessage" \
  -d "chat_id=$CHAT_ID" -d "message_id=$MSG_ID" | python3 -m json.tool
```

If `message_id` is unknown, the local-only scan can only report. For cron jobs, always poll `getUpdates` first (see "Cron workflow: scan + delete" above) — unconsumed updates may still carry the `message_id` needed for deletion.
