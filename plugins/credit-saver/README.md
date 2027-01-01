# credit-saver

Works in every project once it is saved to the claude.ai account.

- **Agent** `credit-saver` (Haiku, low effort): plans a job for the fewest credits and quotes it. Never generates.
- **Skill** `credit-saver`: the ladder (free, cheap, premium), prices, and which Claude model to use.
- **Guard** (`hooks/guard.py`): sends the first paid call of each kind back once with free options, then asks.
  One yes to a cheap call covers the next 9 cheap calls of that tool. Premium calls always ask.

Limits: it only sees tools listed in `guard.py`, and `fal.run` calls typed directly in a shell command. It does not see
spending inside a script, on GitHub Actions, or on a platform's own website.

Tests: `python -m pytest -q tests/test_credit_saver.py` from the repository root.
