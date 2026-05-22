# Multi-Agent Telegram Setup

## Goal
Run multiple Hermes-managed bots in the same Telegram chats without `getUpdates` collisions, with primary-to-worker command delegation.

## Architecture Pattern

```
Primary Agent (default profile)
  └── Commands workers via CLI
      └── Worker Agent (hope profile)
          └── Collects stats, monitors chats
      └── Worker Agent (moderator profile)
          └── Deletes spam, bans users
```

## Steps

1. **Create profile**
   ```bash
   hermes profile create <name>
   ```

2. **Get separate bot token** from @BotFather for each agent.

3. **Configure env**
   ```bash
   cp ~/.hermes/.env ~/.hermes/profiles/<name>/.env
   # Set TELEGRAM_BOT_TOKEN=<unique_token>
   ```

4. **Write SOUL.md** (optional but recommended for dedicated system agents)
   ```markdown
   # <Name> — System Agent
   
   ## Role
   <specific task, e.g., collect chat statistics>
   
   ## Rules
   - Only respond to authorized user ID <id>
   - Do not answer unauthorized users
   - Send results to chat <chat_id>
   ```
   Place at `~/.hermes/profiles/<name>/SOUL.md`

5. **Verify admin rights independently** for each bot in every chat/group (see `SKILL.md` section 1).

6. **Command delegation from primary**
   ```bash
   # Immediate execution
   <name> cron run <job_name>
   
   # Direct script execution
   python3 ~/.hermes/profiles/<name>/scripts/<script>.py
   ```

7. **Cron jobs scoped to profile**
   ```bash
   # Create job that runs inside worker profile
   hermes cron create --name <job> --profile <name> --script <script.py>
   
   # Or shorthand
   <name> cron create --name <job> --script <script.py>
   ```

## Session-Specific Configurations

### Example: Nubia + Hope setup
- **Nubia** (default): primary agent, handles all user commands
- **Hope** (hope profile): stats collector, runs every 12h
  - Token: separate @BotFather token
  - Script: `~/.hermes/profiles/hope/scripts/chat_stats_collector.py`
  - Cron: `hope-chat-stats` every 12h
  - Targets: `-1003992905794` (chat), `-1003969501845` (group)

### Example: Unauthorized user warning cron
When gateway-level `TELEGRAM_ALLOWED_USERS` is not sufficient (e.g., group chats):
```python
# ~/.hermes/scripts/unauthorized_reply.py
# Polls updates, sends warning once per user, tracks state in JSON file
# Schedule: every 6h
```

## Pitfalls
- Never reuse the same token across two running processes — Telegram drops the long-polling connection.
- Cron scripts that call `getUpdates` on a token already used by a gateway will steal updates.
- If you need both gateway and cron on the same token, rely on the gateway's `TELEGRAM_ALLOWED_USERS` and remove the cron's `getUpdates` polling.
- Worker profiles do not inherit the primary's cron jobs — create them separately with `--profile`.
- `hermes profile create` does not copy `.env` automatically — copy manually or the profile will fail to start.
