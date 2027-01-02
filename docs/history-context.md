# Reassessing a problem from historical context

The ontology records interactions so that a bot can understand a recurring problem from what has already happened. This document describes the read-only query and the checks in `src/history_context.py`. Keep the actual interaction history in the local deployment. Only the pseudonymized example in `tests/fixtures/reassessment.json` is part of this repository.

## 1. Record each interaction

Append an interaction record whenever an attempt finishes, the owner corrects the bot, or a reassessment is completed. Do not rewrite earlier failures.

| Field | Meaning |
|---|---|
| `id` | Unique record id |
| `problem_id` | Stable identifier shared by every attempt on the same problem, even when the wording changes |
| `at` | Timestamp with a time zone |
| `kind` | `attempt`, `rescope`, or another context record such as `owner_correction` |
| `result` | For an attempt: `failure` or `success` |
| `outcome_verified` | `true` only when the actual outcome was checked against the source of record |
| `summary` | What was attempted and what happened |
| `cause_evidence` | Evidence for the suspected cause |
| `owner_correction` | The owner's own correction, if any |
| `ruled_out` | Explanations eliminated by this attempt, each tied to what was observed |
| `topic` | Topic tags used to find related interactions |
| `relayed` | `true` for a copied or relayed record; excluded from the query |
| `validated` | For a rescope record: `true` after `check-rescope` passes |

## 2. Query procedure

Do this before any attempt, and always when the owner asks for a reassessment or three attempts have failed.

1. **Identify the problem.** Use the existing `problem_id`. If the new ticket has no id, search the local history for the same affected system or topic and reuse the id when it is the same problem.
2. **Query.** Run `python3 src/history_context.py query HISTORY.json PROBLEM_ID --as-of TIMESTAMP --topic TOPIC`. The result lists that problem's records in time order, its failure count, whether a rescope is due, and everything already ruled out. Related topics return other records as context only; they do not increase the failure count. The optional cutoff prevents later events from leaking into a replay.
3. **Separate evidence from claims.** Prefer the owner's own corrections and observed live outcomes. A bot's report that it finished is not proof. Treat relayed copies as non-evidence.
4. **Restate.** Write the problem in the agent's own words as the observable mismatch between what should happen and what happens. Do not restate the proposed solution from the ticket.
5. **Decide.** Choose `right_problem_wrong_solution` if the desired outcome is correct but earlier methods did not reach it. Choose `wrong_problem` if the earlier attempts addressed a symptom or a different part of the system.
6. **Record and continue.** Save the reassessment as a new `rescope` record, then try a solution that does not repeat an eliminated explanation. Verify the resulting outcome.

A failure count includes failed attempts and declared successes whose outcome check failed. It resets only after a validated rescope or a verified success. If the history is empty or unavailable, say so in the cause evidence and use the owner's current description; do not invent past interactions.

## 3. Reassessment record

| Field | Required content |
|---|---|
| `ticket` | The original request, used only to check for copying |
| `restatement` | The problem in the agent's own words |
| `boundary` | What is inside and outside the problem |
| `cause_evidence` | Observed evidence for the cause |
| `verdict` | `right_problem_wrong_solution` or `wrong_problem` |
| `ruled_out` | Non-empty list of explanations the failures ruled out |
| `history_ids` | Ids of the records used |
| `next_step` | The next attempt, which must address the restated problem |
| `classification`, `level`, `penalty` | `failure_rescope`, `system`, `0` |

Run `python3 src/history_context.py check-rescope HISTORY.json REVIEW.json` before retrying. The check rejects a restatement that copies the ticket or lightly edits it, missing fields, unknown history ids, and any grading that treats the rescope as a bot miss or assigns a penalty. The copy check is lexical: a paraphrase can still misunderstand the problem, so compare the restatement with the recorded evidence.

## 4. Worked example (generalized)

The bots were reading an entire shared update log whenever they started, which used too much context. The ticket was: "Reword the bot instruction files so each bot reads only the updates addressed to it."

- The team rewrote the instruction files to limit reads to updates tagged for that bot or for everyone. A replay of message parsing passed, but most live updates had no recipient tag, so the bots received almost nothing.
- The owner asked whether the log itself was tagging updates for the recipients. The root of the problem was that nothing tagged them.
- The corrective change added recipient tagging when updates are written. A later check of the live log found every live update tagged and no missing updates for any of the receiving bots.

A proper restatement: "The shared log delivers updates without saying who each one is for, so recipients cannot pick out their own messages."

- **Boundary:** from writing an update to the shared log until the intended recipient reads it.
- **Verdict:** `wrong_problem`. The ticket treated the instruction wording as the problem; the actual problem was missing recipient tags in the log.
- **Ruled out:** further rewording of the instruction files cannot deliver updates that carry no recipient tag.
- **Outcome:** prove delivery by checking the live log, not only by checking that the instruction files changed.

The three-attempt history in `tests/fixtures/reassessment.json` is a synthetic illustration of this generalized example.

## 5. Check the outcome

Before declaring work done, run `python3 src/history_context.py check-outcome REPORT.json` on a record containing `declared_done`, `expected_outcome`, `outcome`, `evidence`, `verified` and `source_independent`. Declaring work done without an observed outcome, or with only the bot's own report as evidence, returns `outcome_unverified`. Passing this structural check does not establish that the evidence itself is true.

## 6. Escalation and input requirements

`check_next_attempt` blocks both another attempt and an escalation (`escalating=True`) when a rescope is due and no valid rescope exists. A bot may pause temporarily to write the rescope. Omitted grading metadata on a rescope defaults to a system-level flag with no penalty; explicit metadata that labels it a bot miss or assigns a penalty is rejected. An outcome report must state `declared_done` as true or false.
