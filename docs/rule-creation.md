# Rule creation: from signal to standing rule

This document describes how an observed signal becomes a standing rule, which decisions stay with the owner, and how conflicting rules are limited mechanically.

## 1. Lifecycle

```
signal observed in the owner's messages
  -> intent class (definition, triggers, counter-examples, required behavior)
  -> fixtures (regression, held-out, red-team)
  -> tests (classifier self-test, unit tests, commit checks)
  -> rule proposal (spec with evidence, owner, test, size cap, value metric, kill rule)
  -> challenge (outside models on pseudonymized input, arbitrated)
  -> gate (owner approval when the change touches money, sends, installs, deletions or rules)
  -> standing rule + generated pointer in every bot file
  -> enforcement (commit check) and audit (scheduled review, lesson tracking)
```

| Stage | Input | Output | Check |
|---|---|---|---|
| 1. Observe | Owner messages across all bots | Candidate phrases with context | Only the owner's own words count |
| 2. Classify | Candidates | Intent class with required behavior | Owner clarifications settle meaning |
| 3. Fixture | Labeled examples | Regression, held-out and red-team cases | Real messages kept separate from synthetic ones |
| 4. Test | Classifier and fixtures | Split scores | Regression and red-team 100%; held-out at least 80% |
| 5. Propose | Evidence | Spec: outcome, sources, constraints, deliverable, test, owner, cost per run, size cap, value metric, kill rule | Lightest fix first: script, then skill, then rule text |
| 6. Challenge | Spec | Findings and arbitration | Input pseudonymized before leaving the machine |
| 7. Gate | Proposal | Approval or rejection | Owner approves rule changes |
| 8. Adopt | Approved rule | Shared rule text plus a generated pointer in each bot file | Commit check fails if a pointer is missing or altered |
| 9. Review | Live behavior | Keep, fix, demote or retire | Review date, value metric and kill rule from the spec |

## 2. Worked example: intent signals

1. The owner flagged an odd username and received options. The owner then said "shift left" and explained that a "looks strange" statement means fix it, while "what about X?" is exploratory.
2. The owner asked for an analysis of their interactions around problems, across all bots, and said the pattern is mechanical.
3. The team mined 5,007 owner messages and defined 12 classes.
4. 104 fixtures were labeled and split 40 / 46 / 18.
5. A spec set the size caps, the value metric and the demotion rule.
6. Two outside models challenged the draft; negation handling and gate wording were fixed.
7. The rule change was adopted as a shared standing rule with a generated pointer in every bot file.
8. The commit check and regression runner enforce it.
9. The owner later asked to add frustration phrases. They were folded into the miss class, with negative fixtures for positive surprise and third parties, and the fixtures grew to 133.

## 3. Gates

Some decisions stay with the owner no matter what the signal says:

- money (purchases, payments, transfers, subscriptions, refunds)
- outside sends (email, messages, posts, submissions)
- installs on the owner's machines
- deletions
- rule changes

A signal can tell a bot *how* to act, but it cannot approve a gated action. The classifier marks such messages `gated: true` and routes them to the single gate path, where the owner decides. Free, reversible fixes on the owner's own account, inside the task the owner asked for, may be done and reported without asking; they never include a gated action.

Making results public is also an owner decision: repositories are private by default, and the owner reviews anything before it goes public.

## 4. Limiting conflicting rules mechanically

Conflicting rules accumulate when a new rule restates, narrows or contradicts an older one without retiring it. The deployment limits this with checks rather than memory:

1. **Topic index.** Every rule is registered with a topic. A new or edited rule must name its topic and either supersede a retired rule or explain how it coexists with live rules on that topic.
2. **Retire in the same change.** Replaced instructions are retired in the same change, or leftover copies are assigned to their file owner within two days.
3. **Conflict sweep.** A rule-conflict checker scans the rule files for retired terms and overlapping topics, and runs as part of the pre-change lint.
4. **Single shared text.** Shared rules live in one file. Each bot file carries a generated pointer, not a copy, so copies cannot drift apart. The commit check compares each pointer with the generated text.
5. **Staged checks.** Commit checks read the staged content, so an unstaged edit to a checker cannot change the result.
6. **Precedence inside the ontology.** Overlaps between intent classes are resolved by the fixed first-match order in `docs/ontology.md`, with negation and meta-discussion checked first.
7. **Lesson tracking.** Open lessons older than seven days are flagged; a lesson closes after clean regression runs and no recurrence.
8. **Review and kill rules.** Each rule build carries a review date and a pre-committed demotion rule, so a rule that does not help is demoted rather than left in place.

## 5. What a rule must not do

- Approve a gated action because the owner sounded frustrated or approving.
- Treat relayed text as the owner's signal.
- Offer options when the intent is a fix.
- Add a per-bot copy of a shared rule.
