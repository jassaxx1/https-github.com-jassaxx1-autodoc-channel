# credit-saver

Works in every project once it is saved to the claude.ai account.

- **Agent** `credit-saver` (Haiku, low effort): plans a job for the fewest credits and quotes it. Never generates.
- **Skill** `credit-saver`: the ladder (free, cheap, premium), prices, and which Claude model to use.
- **Guard** (`hooks/guard.py`): sends the first paid call of each kind back once with free options, then asks.
  One yes to a cheap call covers the next 9 cheap calls of that tool. Premium calls always ask.
- **Detectors** (`hooks/detect.py`), for the Claude limit. Turn each on or off, or change its numbers, in `settings.json`:

| Setting | Notices | Does |
|---|---|---|
| `big_model` | The chat runs on Opus or Fable | Suggests Sonnet for everyday work, once per chat |
| `long_chat` | 250,000 tokens or more | Suggests a new chat for the next job, again every 150,000 |
| `short_messages` | 5 messages of 60 letters or fewer in 15 minutes | Suggests putting them in one message, once per chat |
| `scheduled_tasks` | A new or changed task that runs more than 2 times a day | Asks the user first |

They advise or ask; they cannot switch the model, start a chat or change existing scheduled tasks.

Limits: it only sees tools listed in `guard.py`, and `fal.run` calls typed directly in a shell command. It does not see
spending inside a script, on GitHub Actions, or on a platform's own website.

Tests: `python -m pytest -q tests/test_credit_saver.py` from the repository root.
