# Contributing

## Proposing a change

1. Open an issue describing the signal or defect, with a pseudonymized example.
2. Add or change fixtures in `tests/fixtures/cases.json`. Mark synthetic examples with `"origin": "synthetic"`.
3. Keep the three splits: regression for tuning, held-out for scoring, red-team for adversarial cases. Do not move held-out cases into regression after seeing results.
4. Run the tests:

   ```bash
   python3 src/intent_classifier.py selftest
   python3 -m unittest discover -s tests -v
   ```

5. Update the affected documents and `CHANGELOG.md`.

## Requirements for fixtures

- No personal names, bot names, emails, phone numbers, addresses, account fragments, host names, machine or agent ids, message ids, keys or tokens.
- Refer to people and bots by role: "the owner", "Chief of Staff bot", "Admin bot".
- Profanity may appear only as a pattern literal, without surrounding personal context.

## Gates

No intent class may approve money, outside sends, installs, deletions or rule changes. A change that weakens this rule will be rejected.
