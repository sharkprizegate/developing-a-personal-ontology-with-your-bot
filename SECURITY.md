# Security and masking

## What is published

This repository contains a generalized classifier, pseudonymized fixtures and documentation. It does not contain chat transcripts, message indexes, logs, or the mapping from stand-ins to real values.

## How masking works

1. **Deterministic pseudonymizer.** Text is passed through a local script that replaces identifiers with consistent stand-ins by category (people, organizations, accounts, cards, loans, policies, phone numbers, emails, addresses, hosts, and secret-shaped strings). The same real value always maps to the same stand-in within a run. The mapping stays on the local machine and is deleted when the run ends.
2. **Known private strings.** Names, hosts, users and private topic patterns are loaded from an untracked local configuration, never hardcoded in tracked files.
3. **Role substitution.** Bot names are replaced with roles ("Chief of Staff bot", "Admin bot"), and the owner is referred to as "the owner". Message ids and chat positions are removed; fixtures keep only the chat role or "synthetic".
4. **Deployment names in config.** Names a deployment uses for its bots and hosts live in `config/example.json`, not in code.
5. **Identifier gate.** Before any push, an identifier checker scans every text file in the tree with leak patterns for phone numbers, emails, account, card, loan, policy and parcel numbers, keys and tokens, plus the private-string lists. It reports file, line and category, never the value, and fails closed if its inputs cannot be loaded. A push requires zero hits.
6. **Private-string grep.** The whole tree and the git history are also searched for the private-string list and for message-id patterns.
7. **History.** The repository is published as a single clean initial commit, so no earlier unmasked version exists in history.

## Reporting

Report a suspected leak privately to the repository owner. Do not open a public issue that repeats the leaked value.
