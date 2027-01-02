# Ontology specification

This document specifies the intent classes of the personal ontology, the precedence rules that resolve overlaps, and the gate overlay that applies to every class. The reference implementation is `src/intent_classifier.py`.

## 1. Scope and units

- **Unit of classification:** one message written by the owner. The bot reply immediately before it is context only and is not classified.
- **Authorship:** only the owner's own words are signals. Text relayed by another bot, a model, or a scheduled job is not an owner signal, even when it quotes the owner.
- **Output:** a class, the required action, whether the intent is a fix (`fix_intent`), whether options may be offered (`offer_options`), whether the action touches a human gate (`gated`, with the gate names), and the route.

## 2. Class inventory

The deployment defines 14 numbered intent classes (12 initially, plus two added in version 0.3.0). The classifier also returns three residual labels: `rejection` (a bare "No.", specified inside class 12), `directive` (an ordinary instruction), and `other` (no signal).

| # | Class id | Name | Fix intent |
|---|---|---|---|
| 1 | `friction` | Too many / stop asking | yes |
| 2 | `miss_flag` | Miss flag / frustration | yes |
| 3 | `shift_left` | Shift left / solve it | yes |
| 4 | `build_sequence` | Build sequence | no (procedural) |
| 5 | `discretion` | Discretion | no (delegated decision) |
| 6 | `anomaly_fix` | Anomaly statement | yes |
| 7 | `chase_repeat` | Repeat / chase | yes |
| 8 | `delegation_pushback` | Work handed back | yes |
| 9 | `why_problem` | Why-question about a problem | yes |
| 10 | `fact_correction` | Fact correction | yes |
| 11 | `exploratory` | Exploratory question | no |
| 12 | `approval_ack` | Approval / acknowledgement | no |
| 13 | `failure_rescope` | System-level reassessment after repeated failures | no (system-level; no options, gates apply) |
| 14 | `outcome_unverified` | Outcome unverified | yes |
| – | `rejection` | Bare rejection | no |
| – | `directive` | Ordinary instruction | no |
| – | `other` | No signal | no |

"Fix intent" means the owner wants the problem corrected, not a menu of choices. For fix-intent classes, and for discretion, build sequence and failure rescope, `offer_options` is `false`.

## 3. Class definitions

### 3.1 Too many / stop asking (`friction`)
- **Definition:** the owner objects to the volume of approval cards, steps or questions.
- **Triggers:** "too many cards", "too many steps", "too many approvals", "stop asking", "questions you have answers to", "why do I need to approve", "why are two cards popping up", "I've answered it a dozen times", sarcastic praise followed by "another card".
- **Counter-examples:** a neutral question about how approvals work.
- **Required behavior:** stop the routine asks, look up what is already known, fix the cause without offering options, and send any real gate only through the single gate path as one batched decision.

### 3.2 Miss flag / frustration (`miss_flag`)
- **Definition:** the owner names a failure, or expresses frustration at the bots. Frustration is treated as a miss.
- **Triggers (miss):** "this is a miss", "flag as miss", "log as miss", "report ... a miss", "huge miss".
- **Triggers (frustration):** "are you serious", "are you fucking with me", "fucking with me" and censored or softened variants, "do better", "seriously?", and "come on" used as an interjection.
- **Counter-examples (not frustration):** genuine positive surprise ("Are you serious? That's great!"); the same phrase about the owner or a third party ("The contractor needs to do better", "So my family can stop fucking with me"); literal "come on" ("Approvals always come on their own card"); "seriously" as an adverb ("I have not seriously used this machine"); a message that only names or defines the signals; a quoted phrase attributed to someone else.
- **Required behavior:** log the miss, name the root cause one step earlier, and add or tighten the check that catches a repeat. For frustration, also fix it within the gates and lead the reply with what was fixed, with no apology preamble and no options.
- **Design note:** frustration was folded into the miss class rather than made a separate class, because the owner defined its action as treating the message as a miss and the history held too few examples to justify a separate class.

### 3.3 Shift left / solve it (`shift_left`)
- **Definition:** the owner tells the bots to fix the cause earlier instead of asking.
- **Triggers:** "shift left", "solve it", "solve this", "source the error", "hunt it down", "figure it out" at the end of a message, "that's your job", "I didn't have to tell you".
- **Counter-examples:** future tense, "we will solve it entirely", which is not a command.
- **Required behavior:** do the free, reversible work and fix the cause one step earlier; do not ask the owner to choose. "All bots" or "bot wide" generalizes the fix.

### 3.4 Build sequence (`build_sequence`)
- **Definition:** the owner prescribes the build discipline.
- **Triggers:** "Build it. Challenge it. Harden it. Test it in the sandbox."
- **Required behavior:** follow the build path through challenge, hardening and a sandbox test before anything goes live. Gates still apply.

### 3.5 Discretion (`discretion`)
- **Definition:** the owner delegates the decision.
- **Triggers:** "as you see fit", "resolve it as appropriate", "use your judgment", "you decide".
- **Required behavior:** decide within the gates, do it, and tell the owner what was done. No options card.

### 3.6 Anomaly statement (`anomaly_fix`)
- **Definition:** a statement, not a question, that something is weird, strange, odd, off, wrong, incorrect, messy or out of whack.
- **Triggers:** "the username looked weird", "strange email", "your math is wrong", "the numbers are off", "out of whack". Also a question that asks for a fix ("Could we fix the broken login?") and a "what about" that carries a complaint or fix request ("What about the duplicate charge? That's the third time.").
- **Counter-examples:** "Is this weird?" (a question: exploratory); "Strange times." (conversational); "Weird. Oh well. Move that into the inbox." (dismissed, followed by an instruction); "The username looks fine."
- **Required behavior:** check the flagged item against its source of record and correct it within the gates. Do not offer options. Tell the owner what was checked and corrected.
- **Owner clarification:** a "this looks strange" statement means fix it; a "what about X" question is exploratory unless it carries a complaint.

### 3.7 Repeat / chase (`chase_repeat`)
- **Definition:** the owner has had to repeat or chase an earlier ask.
- **Triggers:** "why am I chasing", "asked twice", "you are, again, ignoring my ask", "keep having to ask", "still missing", "broken again".
- **Required behavior:** treat the earlier ask as still open, finish it, and fix why it repeated.

### 3.8 Work handed back (`delegation_pushback`)
- **Definition:** the owner is being asked to do work the bots could do.
- **Triggers:** "can't you do that?", "why am I doing this and not you?", "don't make me ask", "you should have understood", "if I have to book it".
- **Required behavior:** do the step or route it to the owning bot; do not hand it back.

### 3.9 Why-question about a problem (`why_problem`)
- **Definition:** the owner asks why something went wrong.
- **Triggers:** "why wasn't X installed?", "why is junk left in my inbox?", "why did you not notify me?"
- **Counter-examples:** "why not", "tell me why", "that's why", "explain why" and similar informational uses.
- **Required behavior:** find the cause and fix it within the gates; answer the why in one line.

### 3.10 Fact correction (`fact_correction`)
- **Definition:** the owner corrects a bot's statement.
- **Triggers:** "No. <fact>", "that's not correct", "it's X, not Y", "I meant".
- **Counter-examples:** "No problem", "No, that's fine" (acknowledgements); a bare "No." (rejection).
- **Required behavior:** the owner's facts override. Use the owner's fact, drop the contradicted assumption, and do not ask the owner to reconfirm.

### 3.11 Exploratory question (`exploratory`)
- **Definition:** the owner asks about a possibility without flagging a problem.
- **Triggers:** "what about X?", "should we ...?", "could we ...?", "would it ...?", "what if ...?", "how can we ...?", and "Is this weird?".
- **Counter-examples:** the same openings with a complaint or fix request, which are `anomaly_fix`.
- **Required behavior:** answer the question and give one recommendation; change nothing unless the owner also flags a problem.

### 3.12 Approval / acknowledgement (`approval_ack`) and bare rejection (`rejection`)
- **Definition:** a short acceptance of the prior proposal, or a bare refusal.
- **Triggers (approval):** "Good", "Fine", "OK", "Approved", "Yes", "Do it", "Go ahead", "This is the way", "Bingo", "No problem".
- **Triggers (rejection):** a bare "No.", "Nope.", "Nah."
- **Required behavior:** for approval, proceed with the prior proposal within the gates and do not re-ask. "This is the way" also locks that pattern as the standard. For rejection, do not proceed; apply any alternative the owner states.

## 4. Precedence and conflict resolution

Classification is first-match, in this order. Earlier checks exist to stop a later pattern from misfiring.

1. **Meta statements** that define or discuss signals (including frustration phrases named as examples) are `other`.
2. **Negated signals** ("don't shift left on this one, ask me first") are `directive`: follow the owner's stated instruction. This check runs before every class.
3. `friction`
4. Frustration, returned as `miss_flag`
5. `miss_flag` (after an owner statement that a rescope is not a miss), then `failure_rescope` and `outcome_unverified` (§8), then the governance and effort signals specified in §7 (version 0.2.0)
6. `shift_left`, unless the phrase is future tense
7. `build_sequence`
8. `discretion`
9. Requests for an assessment ("Tell me what's wrong with ...") are `directive`; conversational comments ("Strange times.") are `other`
10. "Is this weird?" style questions are `exploratory`
11. "What about" phrased as a complaint or fix request is `anomaly_fix`
12. `anomaly_fix` statements, unless dismissed or opened with "what about"
13. `chase_repeat`
14. `delegation_pushback`
15. `why_problem`
16. A question that asks for a fix is `anomaly_fix`
17. "What about" with a complaint tail is `anomaly_fix`
18. `exploratory`
19. "No problem" / "No, that's fine" are `approval_ack`
20. Bare "No." is `rejection`
21. `fact_correction`
22. `approval_ack`
23. Imperatives are `directive`
24. Otherwise `other`

Rationale for the order: complaints about process (friction) and named misses outrank general fix instructions, because they carry an extra obligation to log or to reduce asks. Exploratory questions are checked late so that a question carrying a complaint is caught as a fix first.

## 5. Gate overlay

Gates are evaluated after classification and never change the class.

- **Gated actions:** money (buy, pay, order, transfer, refund, subscribe, or a currency amount), outside sends (send, email, reply, forward, submit or post to someone), installs, deletions (delete, remove, wipe, erase, shred, cancel), and rule changes.
- **Rule:** no signal approves a gated action, whether the bot does the step itself or routes it to another bot. A gated result routes to the single gate path.
- **Acknowledgement limit:** "Good" lets the prior proposal proceed only inside the gates. "Good. Now delete the old rule file." is gated.
- **Free, reversible fixes** on the owner's own account, inside the task the owner asked for, are not gates, and they never include any of the five gated actions.
- **Exploratory questions** about gated actions ("Should we delete the old backups?") are questions, not instructions, and are not marked as gated actions.

## 6. Output contract

```json
{
  "class": "anomaly_fix",
  "action": "...",
  "fix_intent": true,
  "offer_options": false,
  "gated": false,
  "gates": [],
  "route": "owner bot",
  "why": "anomaly or wrongness statement"
}
```

## 7. Governance and effort signals (version 0.2.0)

The owner gave these signals in the update window 2027-01-02. Each has only one or two real owner messages, and each fits an existing class, so per `docs/updating.md` they extend existing classes with a signal-specific `action` instead of adding classes. The 12 classes, the gate rules and the output fields are unchanged.

| Signal | Meaning | Class | Example (pseudonymized) | Required behavior |
|---|---|---|---|---|
| `soften` | Constraint on unsupported claims | `fact_correction` | "Soften the claims then. I can't use real numbers or specific stories." | Apply the owner's constraint: soften unsupported claims, and do not invent numbers, figures, stories or examples. |
| `boundaries` | Boundaries first; constraint versus crutch | `fact_correction` | "Can't find a root cause until you define boundaries of a problem." | Define the problem and its boundaries before looking for a root cause. Keep a cap that protects a real boundary (budget, usage, safety gate); a cap that only hides an unfound cause is a crutch to fix. |
| `enforced` | Enforced boundaries | `build_sequence` | "AI is as lazy as humans, just faster, until boundaries are firmly established and enforced." | Do not rely on written intent alone: define the problem's boundaries first and enforce them with checks, because AI takes the shortest path as humans do, only faster. |
| `root` | Demand for a permanent fix | `why_problem` | "There has to be a way to correct the breakdown." | Find the root cause within the problem's boundaries and fix it permanently within the gates; do not settle for a restart, patch or workaround. Verify that the fix holds. |
| `simplify` | Approval to simplify | `discretion` | "Simplify what can be simplified." | Simplify what can be simplified without losing meaning or required checks; keep existing gates (money, outside sends, installs, deletions, rule changes) and tell the owner what changed. |
| `process` | Mandatory challenge and backtest | `build_sequence` | "Follow the standard challenge process and backtest it." | Follow every required process step: confirm the problem and its boundaries, challenge the work with outside models, and backtest quality and fidelity. No escape hatch counts as completing a step. |
| `process_miss` | Skipped required process is a miss | `miss_flag` | "Skipping the challenge and backtesting is cutting corners and masking." | Log the miss, complete every skipped required step (correct problem and boundaries, outside challenge, backtest), and close escape hatches that let a bypass look like a review. |
| `faster` | Go faster by shifting left | `shift_left` | "Go faster doesn't mean ignore standards." | Shift left: find ways to go faster by catching problems earlier, simplifying, and automating checks. Keep every required process step and standard; speed never justifies skipping a challenge or backtest. |
| `effort` | Proportional effort (future state) | `build_sequence` | "Route work and assign effort based on proportional requirements." | Future-state design: record the effort each task needs. Route work and set effort in proportion to the need; start at medium, have two adversarial models challenge it, and use maximum effort only for the fixes and edge cases. Do not dispute every finding. |
| `outside` | Outside perfection prompts | `fact_correction` | "Never paste outside perfection prompts into the bots wholesale." | Treat an outside prompt as scoped to its author's context and constraints. Take only the applicable idea, in our own words; never paste it wholesale into our bots. |

- **Skipped process:** not using the team's AI challenge, not backtesting quality and fidelity, and not confirming the right solution to the right problem are laziness, cutting corners, or masking. An escape hatch such as `Reviewed-by: none`, which makes a skipped review look official, is masking.
- **Faster work:** going faster means shifting left through earlier detection, simplification and automated checks. It never means ignoring standards.
- **Simplification:** approval to simplify covers only what can be simplified within existing gates. Merging or removing rules still goes through the rule-change gate.
- **Future state:** proportional effort is a design rule for when effort levels can be selected. The classifier only describes it; it does not set a model's effort.
- **Outside prompts:** an outside prompt written for an unconstrained lab may be wrong for a deployment with cost limits. Extract the applicable idea and rewrite it for this deployment.

**Precedence.** These signals run after the existing explicit miss flag and before the existing `shift_left` patterns (between steps 5 and 6 in §4). A miss flag for skipped process wins over other governance signals in the same message; otherwise the earliest governance signal in the message sets the class, and the `action` contains every governance signal found. An explicit delegation ("as you see fit") in the same message keeps `discretion` as the class and adds the governance actions, unless the message flags a skipped process.

A negated governance occurrence is skipped, so another governance signal in the same message still applies; if only negated governance signals remain, the result is `directive`.

**Counter-examples.** Exploratory questions ("Should we simplify what can be simplified?"), negated signals ("Don't simplify what can be simplified."), phrases attributed to someone else, and definitions of a signal do not trigger these actions. Literal uses ("Soften the butter") and third-party descriptions ("The contractor is lazy") are not governance signals. The gate overlay in §5 applies to all of them.

## 8. Repeated failures and unverified outcomes (version 0.3.0)

### 8.1 Reassess after repeated failures (`failure_rescope`)
- **Definition:** a system-level flag that the team may be focusing on the wrong problem or the wrong solution. After three failed attempts on the same problem, the bot must reassess before another attempt; the owner does not need to send a message, because `history_context.query_history` raises the flag from recorded interactions.
- **Triggers:** "After 3 tries we need to evaluate if we understand the problem", "wrong solution to the right problem", "restate the problem in your own words", "name what the failures ruled out".
- **Required behavior:** pause further attempts. Do not just stop and escalate. Query past interactions as described in `docs/history-context.md`; restate the problem in the agent's own words, not copied from the ticket; state the boundary and cause evidence; decide whether it is the **right problem with the wrong solution** or the **wrong problem**; and name **what the failures ruled out**. Only then start another attempt. Restating the problem this way has reduced cost and build time.
- **Grading:** restating or reassessing a problem is **not a failure of the bot**. Record `level` as `system` and `penalty` as `0`; do not map it to `miss_flag`, log a bot miss, or deduct points. Skipping a rescope that is due, by retrying or escalating without one, **is** `miss_flag`.
- **Output:** `fix_intent` is `false` because this is a system-level reassessment rather than a correction attributed to the bot. `offer_options` is `false`, and human gates still apply.
- **Counter-examples:** three successful attempts or unrelated uses of "three"; writing an unrelated note in one's own words; an exploratory question; a negated instruction; a quoted instruction from someone else.

### 8.2 Outcome unverified (`outcome_unverified`)
- **Definition:** work is declared done, or is about to be declared done, without proof of the actual outcome. The owner describes this as delivering "90% of an answer". Skipping the outcome check is the same incomplete work as repeating an attempt without reassessing.
- **Triggers:** "90% of an answer", "you declared it done without verifying the outcome", "verify the outcome before calling the job done", a skipped outcome check.
- **Required behavior:** treat the work as incomplete, check the actual outcome against the source of record, record the evidence, and finish what is missing. If this reveals a third failed attempt, perform the `failure_rescope` procedure.
- **Counter-examples:** a reported percentage unrelated to an incomplete answer; work whose outcome was verified; an exploratory question.

**Precedence.** An owner statement that a rescope is not a bot miss, or an instruction not to log an unverified outcome as a miss, is checked after friction and frustration and before explicit miss flags, regardless of sentence order. A separate explicit miss still makes the message miss_flag and preserves the actions for every matched signal. Otherwise these signals are checked after explicit miss flags and before the governance signals in §7. A message that names skipped reassessment is `miss_flag`. If a message contains both new signals, the earliest one sets the class and the action includes both.
