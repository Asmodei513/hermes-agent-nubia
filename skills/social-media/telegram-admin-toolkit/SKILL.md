---
name: telegram-admin-toolkit
title: Telegram Admin Toolkit
description: Administer Telegram chats and groups via Bot API — scan members, verify rights, moderate content, and enforce a single-owner reply policy.
tags:
  - telegram
  - bot-api
  - moderation
  - administration
  - chat-scan
---

# Telegram Admin Toolkit

Umbrella skill for managing Telegram chats and groups through the Bot API. Covers member scanning, permission verification, message deletion, and enforcing a "reply only to owner" behavior policy.

## When to use
- You need to check how many users are in a chat/group.
- You need to verify bot admin rights (can_delete_messages, can_restrict_members, etc.).
- You need to delete messages or test send/delete flows.
- The user wants the bot to monitor others but **never reply to anyone except them**.
- You see `error_code: 404` when trying to delete a message.

## Core API calls

All calls use `https://api.telegram.org/bot<TOKEN>/METHOD`.

### 1. Get member count
```bash
curl -s "https://api.telegram.org/bot$TOKEN/getChatMemberCount?chat_id=<CHAT_ID>"
```

### 2. Get administrators
```bash
curl -s "https://api.telegram.org/bot$TOKEN/getChatAdministrators?chat_id=<CHAT_ID>"
```
Returns `status: creator` and `status: administrator` entries with full permission flags.

### 3. Check bot rights in a chat
```bash
# Get bot ID first
BOT_ID=$(curl -s "https://api.telegram.org/bot$TOKEN/getMe" | grep -o '"id":[0-9]*' | head -1 | cut -d: -f2)

# Check membership
curl -s "https://api.telegram.org/bot$TOKEN/getChatMember?chat_id=<CHAT_ID>&user_id=$BOT_ID"
```

### 4. Send and delete messages
```bash
# Send
MSG=$(curl -s -X POST "https://api.telegram.org/bot$TOKEN/sendMessage" \
  -d "chat_id=<CHAT_ID>" -d "text=Test")
MSG_ID=$(echo "$MSG" | grep -o '"message_id":[0-9]*' | head -1 | cut -d: -f2)

# Delete
curl -s -X POST "https://api.telegram.org/bot$TOKEN/deleteMessage" \
  -d "chat_id=<CHAT_ID>" -d "message_id=$MSG_ID"
```

## Behavior policy: owner-only replies

Some users require the bot to **monitor all messages but only respond to a specific owner**.

### Rules
1. Identify the owner's `user_id` and store it (e.g., `OWNER_ID=1233532242`).
2. When processing incoming messages, check `message.from.id`.
3. If `from.id != OWNER_ID`, read/save the message for monitoring, but **do NOT reply**.
4. If `from.id == OWNER_ID`, process commands normally.

### Implementation via memory
Save to persistent `memory` target:
- `owner_id`: the Telegram user ID of the person who controls the bot.
- `allowed_behavior`: "reply only to owner_id; monitor all others silently".

## Automated Content Scanning

Use this workflow to scan recent messages for malicious content and delete matches immediately.

### What to scan for
1. **Crypto addresses**: Bitcoin (`1...`, `3...`, `bc1...`) and Ethereum (`0x...`)
2. **Suspicious domains**: `.ir`, `.xyz`, `.onion` TLDs in URLs
3. **Executable files**: `.exe`, `.bat`, `.sh` attachments or links
4. **Phishing links**: `bit.ly`, `tinyurl`, `t.co`, `is.gd`, `cutt.ly`, `ow.ly`
5. **IP addresses**: Raw IPv4 addresses that may be C2 or malicious endpoints

### Where to find messages
Hermes stores conversation history in `~/.hermes/state.db` (`messages` table) and logs inbound Telegram messages in `~/.hermes/logs/gateway.log`.

```bash
# Query recent user messages from the local DB
python3 -c "
import sqlite3
conn = sqlite3.connect('/root/.hermes/state.db')
cursor = conn.cursor()
cursor.execute('SELECT id, role, content, platform_message_id FROM messages WHERE role=\"user\" ORDER BY timestamp DESC LIMIT 100')
for row in cursor.fetchall():
    print(row)
"
```

```bash
# Parse inbound messages from gateway log
grep -E "inbound message: platform=telegram" /root/.hermes/logs/gateway.log | tail -50
```

### Scan script (run via cron)
See `references/content-scan-patterns.md` for a ready-to-run Python scanning script that checks both sources and attempts deletion via the Bot API.

## Verification checklist
Before attempting moderation, always verify:
- [ ] Bot is in the target chat/group.
- [ ] Bot has `status: administrator`.
- [ ] `can_delete_messages: true` (for message removal).
- [ ] `can_restrict_members: true` (for bans/mutes).

## Pitfalls

| Symptom | Cause | Fix |
|---------|-------|-----|
| `{"ok":false,"error_code":404}` on deleteMessage | Bot lacks `can_delete_messages` or message does not exist | Verify admin rights with `getChatMember`; check message_id |
| `{"ok":false,"error_code":403}` | Bot is not an admin or was demoted | Re-add bot as admin with correct rights |
| `getChatMemberCount` returns lower than expected | Count excludes banned/kicked users who are still in DB | This is normal; use `getChatAdministrators` + message analysis for active users |
| Bot replies to unwanted users | Missing owner-only filter in handler | Gate every response behind an `if user_id == OWNER_ID` check |
| Cannot find Telegram `message_id` for deletion | Hermes `state.db` often stores `platform_message_id` as NULL for Telegram messages; the gateway consumes `getUpdates` so direct polling returns empty | Use the gateway log to correlate text → approximate time → Bot API `getUpdates` with offset, or capture `message_id` directly from the raw `Update` object before it is consumed |

## References
- `references/chat-scan-recipe.md` — step-by-step recipe for scanning a chat and identifying non-owner members.
