---
name: discord-backroom
description: >
  Design and implement Discord bot workflows for private servers, backroom
  channels, and operator-only collaboration. Use when adding a bot to a
  Discord server, needing mention-only replies, listen-only monitoring channels,
  slash commands, channel allowlists, or safe token handling.
  Triggers on: "Discord bot", "backroom", "private channel bot",
  "mention-only Discord", "listen-only channel", "Discord app",
  "Discord slash command", "install bot in server".
metadata:
  tags: [discord, bot, backroom, community, permissions, channels, slash-commands]
  tier: general
  domain: product
when_to_apply: When adding or refining Discord bot behavior for private server workflows
license: MIT
---

# Discord Backroom

Use this skill to add Discord as a controlled bot surface, not as a human-account workflow.

## When to Use

- A bot needs to join a private Discord server or operator-only backroom
- The rollout should start with channel allowlists and mention-only replies
- The system should observe traffic in one channel and respond in another
- Slash commands or bot event hooks need to be planned
- A local agent should expose a safe Discord transport

## Workflow

1. **Treat Discord as an app integration.**
   Use a Discord application and bot token, not a personal account or invite-only manual login flow.

2. **Start in a restricted server slice.**
   Limit the rollout to a private channel or category before enabling any broader participation.

3. **Lock down response behavior.**
   Prefer mention-only replies, ignore direct messages unless explicitly needed, and ignore other bots unless there is a specific cross-bot design.

4. **Separate listen and speak surfaces.**
   Use listen-only channels for observation or synthesis and response channels for explicit interaction.

5. **Keep credentials out of chat and out of the repo.**
   Store Discord tokens in environment variables or a secret store and rotate them immediately if exposed.

6. **Verify permissions and events before expansion.**
   Confirm install context, bot permissions, channel IDs, and runtime event handling in a private test path first.

## Guardrails

- Do not use a personal Discord account as the automation surface
- Do not deploy the bot broadly before restricting channels
- Do not commit bot tokens or application secrets to version control
- Do not allow uncontrolled bot-to-bot loops without explicit logic and channel boundaries

## Environment Configuration

Safe Discord bot configuration uses environment variables:

```bash
DISCORD_API_TOKEN=<your-bot-token>
DISCORD_APPLICATION_ID=<your-app-id>

# Channels where the bot is allowed to respond
DISCORD_CHANNEL_IDS=<channel-id-1>,<channel-id-2>

# Channels where the bot should watch but stay silent
DISCORD_LISTEN_CHANNEL_IDS=<channel-id-3>

# Safety defaults (recommended for initial rollout)
DISCORD_RESPOND_ONLY_TO_MENTIONS=true
DISCORD_IGNORE_BOT_MESSAGES=true
DISCORD_IGNORE_DIRECT_MESSAGES=true

# Test channel for verification
DISCORD_TEST_CHANNEL_ID=<test-channel-id>
```

## Channel Strategy

| Channel Type | Setting | Behavior |
|-------------|---------|----------|
| Response channels | `DISCORD_CHANNEL_IDS` | Bot reads and replies |
| Listen-only | `DISCORD_LISTEN_CHANNEL_IDS` | Bot reads only, never replies |
| Test channel | `DISCORD_TEST_CHANNEL_ID` | Isolated verification before wider rollout |

## Rollout Checklist

Before expanding access:

- [ ] Bot installs successfully into the intended server context
- [ ] Expected channels are allowlisted
- [ ] Mentions produce responses only in approved channels
- [ ] Listen-only channels do not generate accidental replies
- [ ] Slash commands and permissions behave as intended
- [ ] No bot-to-bot loops observed
- [ ] Token is stored in environment variable, not in code or chat

## Rate Limiting

When multiple agents share a channel, implement posting limits to prevent spam:

- Per-agent cooldown (e.g., 5 minutes between unprompted posts)
- Close-detection: suppress posts after a conversation concludes
- Mention exceptions: always allow responses to direct @-mentions

See `rate-limiter/` in this repository for a filesystem-based implementation.

## Security Notes

- Discord bot tokens grant significant permissions -- treat them like passwords
- Rotate immediately if a token appears in logs, chat, or version control
- Scope bot permissions to the minimum required (Message Content Intent only if needed)
- Use separate tokens for separate bots -- never share tokens between systems
