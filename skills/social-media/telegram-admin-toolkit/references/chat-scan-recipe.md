# Chat Scan Recipe

## Goal
Scan a Telegram chat or group to count members, list admins, and identify non-owner users to be silently monitored.

## Prerequisites
- Bot token in env (e.g., `TELEGRAM_BOT_TOKEN`).
- Bot is already an admin in the target chat.

## Steps

### 1. Resolve token
```bash
TOKEN="<your_bot_token>"
```

### 2. Get bot ID
```bash
BOT_ID=$(curl -s "https://api.telegram.org/bot$TOKEN/getMe" | python3 -c "import sys,json; print(json.load(sys.stdin)['result']['id'])")
echo "Bot ID: $BOT_ID"
```

### 3. Get member count
```bash
curl -s "https://api.telegram.org/bot$TOKEN/getChatMemberCount?chat_id=<CHAT_ID>" | python3 -m json.tool
```

### 4. Get administrators (identify owner)
```bash
curl -s "https://api.telegram.org/bot$TOKEN/getChatAdministrators?chat_id=<CHAT_ID>" | python3 -m json.tool
```
- The entry with `"status": "creator"` is the owner.
- Record `result[].user.id` as `OWNER_ID`.

### 5. Verify bot rights
```bash
curl -s "https://api.telegram.org/bot$TOKEN/getChatMember?chat_id=<CHAT_ID>&user_id=$BOT_ID" | python3 -m json.tool
```
- Must see `"status": "administrator"`.
- Must see `"can_delete_messages": true` for moderation tasks.

### 6. Test send + delete
```bash
MSG=$(curl -s -X POST "https://api.telegram.org/bot$TOKEN/sendMessage" \
  -d "chat_id=<CHAT_ID>" -d "text=Auth test")
MSG_ID=$(echo "$MSG" | python3 -c "import sys,json; print(json.load(sys.stdin)['result']['message_id'])")

curl -s -X POST "https://api.telegram.org/bot$TOKEN/deleteMessage" \
  -d "chat_id=<CHAT_ID>" -d "message_id=$MSG_ID" | python3 -m json.tool
```
Expected: `{"ok": true, "result": true}`

### 7. Compute non-owner count
Non-owner members = `getChatMemberCount.result` - admin count (creator + bot + other admins).
If non-owner members > 0, the bot must silently monitor them and never reply.

## Recording results
Save to `memory`:
```
owner_id: <OWNER_ID>
chat_id: <CHAT_ID>
behavior: reply only to owner_id; monitor all others silently
```
