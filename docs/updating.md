# Proposed method for keeping the ontology updated

## Cadence

- **Monthly**, on a fixed day, run the routine update.
- **On a new class or signal**, run the same update immediately: when the owner names a new phrase, corrects a classification, or a bot misreads a signal.
- **At each scheduled review**, apply the kill or demotion rule from the build spec.

## Update procedure

1. **Collect.** Gather the owner's messages since the last update across all bots. Drop relayed messages. Keep the corpus on the local machine.
2. **Mine.** Run the classifier over the new messages. List messages labeled `other` or `directive` that the owner followed with a correction, a repeat, or a frustration phrase; these are candidate missed signals. Count known signal phrases.
3. **Compare with outcomes.** For each fix-intent message, check whether the bot fixed the problem, relayed a gate, or offered options. Record the share that got a fix.
4. **Propose changes.** For each candidate, propose one of: a new trigger for an existing class, a new counter-example, a precedence change, or a new class. A new class needs enough real examples and a distinct required behavior; otherwise fold it into an existing class, as frustration was folded into the miss class.
5. **Add fixtures.** Add real examples to regression or held-out, and adversarial variants to red-team, including negatives. Never move a held-out case into regression after seeing its result; collect fresh held-out cases instead.
6. **Rerun tests.** Run `python3 src/intent_classifier.py selftest` and `python3 -m unittest discover -s tests -v`. Regression and red-team must be 100%; held-out must stay at or above 80%.
7. **Challenge material changes.** A new class or precedence change goes through the outside-model challenge on pseudonymized input.
8. **Update the documents.** Update `docs/ontology.md`, `docs/patterns.md` (frequencies, with the new window), `docs/cost.md` (new spend figures, marked measured or unavailable) and `CHANGELOG.md`.
9. **Re-mask.** Run the pseudonymizer over every changed file. Replace names with roles, and remove message ids, account fragments, host names and contact details.
10. **Leak gate.** Run the identifier gate and the private-string grep over the whole repository and its git history. Zero hits are required.
11. **Version bump.** Patch for trigger or fixture changes, minor for a new class or precedence change, major for a change to the gate rules or output contract.
12. **Owner review.** Commit to the private repository. The owner reviews any change before the repository, or an update to it, is made public.

## Retirement

If a signal stops appearing and its underlying problem is fixed, keep the class but mark it dormant in `docs/patterns.md` with the last-seen date. Remove a class only through the rule-change gate.
