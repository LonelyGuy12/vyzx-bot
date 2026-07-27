# Vyzx Bot

A clean, modular Discord bot built with [discord.py v2](https://discordpy.readthedocs.io/).

## Project Structure

```
vyzx-bot/
├── bot.py            ← Entry point; auto-loads all cogs
├── cogs/
│   └── general.py    ← Sample cog (ping, hello, info)
├── .env              ← Secret token (never commit this)
├── .gitignore
├── requirements.txt
└── README.md
```

## Quick Start

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the bot
python bot.py
```

## Adding a New Cog

1. Create a new file in `cogs/`, e.g. `cogs/moderation.py`.
2. Define a class that inherits from `commands.Cog`.
3. Add an `async def setup(bot)` function at the bottom.
4. The bot will pick it up automatically on next restart.

## Commands

| Command | Type   | Description               |
|---------|--------|---------------------------|
| `/ping` | Slash  | Shows bot latency         |
| `/hello`| Slash  | Greets the user           |
| `!info` | Prefix | Shows bot info embed      |
| `!help` | Prefix | Lists all prefix commands |
