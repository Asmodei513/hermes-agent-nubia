# Hermes Agent Nubia — Full System Backup

Complete backup of the Hermes Agent system for user `asmodei`.

## Structure

```
hermes-agent-nubia/
├── README.md                          # This file
├── SOUL.md                            # Main agent persona (Nubia)
├── .gitignore                         # Sensitive file exclusions
├── config/
│   ├── .env.template                  # Environment template (sanitized)
│   └── config.yaml                    # Hermes configuration
├── skills/                            # All installed skills (~70+)
│   ├── github/
│   ├── mlops/
│   ├── creative/
│   ├── devops/
│   ├── research/
│   └── ...
├── scripts/                           # Custom automation scripts
│   ├── unauthorized_reply.py          # (deprecated) unauthorized user handler
│   ├── chat_stats_collector.py        # Hope: chat statistics collector
│   ├── chat_msg_limiter.py            # Group chat message limiter
│   └── evolve_skills_queue.py         # Automated skill evolution pipeline
├── plugins/
│   └── mnemosyne/                     # Mnemosyne memory plugin
├── profiles/
│   └── hope/
│       ├── SOUL.md                    # Hope agent persona
│       ├── config/
│       │   └── .env.template          # Hope environment template
│       └── scripts/
│           └── chat_stats_collector.py # Hope stats script
└── docs/                              # Additional documentation
```

## Agents

### Nubia (Primary)
- **Bot:** @NubiAi_bot
- **Profile:** default
- **Role:** Main assistant for asmodei — pentest, coding, system management
- **Persona:** Direct, concise, no explanations, no confirmation needed

### Hope (Secondary)
- **Bot:** @Hopppppeai_bot
- **Profile:** `/root/.hermes/profiles/hope/`
- **Role:** Chat statistics collector and monitoring agent
- **Cron:** Every 12 hours collects user stats (name, ID, last message)

## Key Features

### Dual-Agent Setup
- Nubia commands Hope by running scripts in Hope's profile
- Separate bot tokens prevent getUpdates conflicts
- Both admin in Telegram group (-1003969501845) and chat (-1003992905794)

### Chat Policy
- **DMs:** Only respond to asmodei (ID: 1233532242)
- **Group chats:** Respond to others with 10-message limit per user
- Counter tracked in `chat_msg_limiter.py`

### Automated Tasks (Cron)
| Job | Schedule | Purpose |
|-----|----------|---------|
| GitHub-News-Feed | every 240m | Security release monitoring |
| MaliciousContentFilter | every 5m | Scans for crypto addresses, suspicious domains |
| hope-chat-stats | every 12h | Hope collects chat statistics |
| evolve-skills-queue | every 6h | Auto-evolves skills via DSPy/GEPA |

### Skill Evolution
- Pipeline: `evolve_skills_queue.py`
- Models: glm-5 (optimizer), deepseek-v4-flash (eval)
- Queue: github-code-review → github-issues → github-pr-workflow → systematic-debugging → test-driven-development → writing-plans → requesting-code-review

### Memory Plugins
- **Mnemosyne 3.0.0** — Local-first AI memory with SQLite + vector search + temporal graph
- Tools: remember, recall, stats, scratchpad, graph_query, sleep, invalidate

## Security

### Access Control
- `TELEGRAM_ALLOWED_USERS=1233532242` (can be disabled for group chat mode)
- Gateway blocks unauthorized users at first line of defense

### Sensitive Data
All actual API keys, tokens, and secrets are stored in `.env` files which are **excluded** from this repository via `.gitignore`. Use `.env.template` files to recreate configurations.

## Installation

1. Clone this repository
2. Copy `.env.template` to `.env` and fill in your tokens
3. Install Hermes Agent (v0.14.0+)
4. Copy skills to `~/.hermes/skills/`
5. Copy scripts to `~/.hermes/scripts/`
6. Enable plugins: `hermes plugins enable mnemosyne`

## Requirements

- Hermes Agent v0.14.0+
- Python 3.11+
- DSPy, GEPA (for skill evolution)
- Mnemosyne (for enhanced memory)

## Author

asmodei / @eminentians
