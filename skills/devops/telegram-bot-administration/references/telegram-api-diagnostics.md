# Telegram API Diagnostics — Reference

## Get Bot Info
```bash
TOKEN="<BOT_TOKEN>"
curl -s "https://api.telegram.org/bot$TOKEN/getMe" | python3 -m json.tool
```

## Check Bot Permissions in Chat
```bash
TOKEN="<BOT_TOKEN>"
BOT_ID=$(curl -s "https://api.telegram.org/bot$TOKEN/getMe" | grep -o '"id":[0-9]*' | head -1 | cut -d: -f2)
curl -s "https://api.telegram.org/bot$TOKEN/getChatMember?chat_id=<CHAT_ID>&user_id=$BOT_ID" | python3 -m json.tool
```

## Send Message
```bash
curl -s -X POST "https://api.telegram.org/bot$TOKEN/sendMessage" \
  -d "chat_id=<CHAT_ID>" \
  -d "text=<TEXT>"
```

## Delete Message
```bash
curl -s -X POST "https://api.telegram.org/bot$TOKEN/deleteMessage" \
  -d "chat_id=<CHAT_ID>" \
  -d "message_id=<MSG_ID>"
```

## Get Chat Member Count
```bash
curl -s "https://api.telegram.org/bot$TOKEN/getChatMemberCount?chat_id=<CHAT_ID>"
```

## Get Chat Administrators
```bash
curl -s "https://api.telegram.org/bot$TOKEN/getChatAdministrators?chat_id=<CHAT_ID>" | python3 -m json.tool
```

## Get Chat Info
```bash
curl -s "https://api.telegram.org/bot$TOKEN/getChat?chat_id=<CHAT_ID>" | python3 -m json.tool
```
