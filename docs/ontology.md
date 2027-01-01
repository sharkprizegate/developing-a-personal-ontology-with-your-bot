# Ontology specification

This document specifies the intent classes of the personal ontology, the precedence rules that resolve overlaps, and the gate overlay that applies to every class. The reference implementation is `src/intent_classifier.py`.

## 1. Scope and units

- **Unit of classification:** one message written by the owner. The bot reply immediately before it is context only and is not classified.
- **Authorship:** only the owner's own words are signals. Text relayed by another bot, a model, or a scheduled job is not an owner signal, even when it quotes the owner.
- **Output:** a class, the required action, whether the intent is a fix (`fix_intent`), whether options may be offered (`offer_options`), whether the action touches a human gate (`gated`, with the gate names), and the route.

## 2. Class inventory

The deployment defines 12 numbered intent classes. The classifier also returns three residual labels: `rejection` (a bare "No.", specified inside class 12), `directive` (an ordinary instruction), and `other` (no signal).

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
| – | `rejection` | Bare rejection | no |
| – | `directive` | Ordinary instruction | no |
| – | `other` | No signal | no |

"Fix intent" means the owner wants the problem corrected, not a menu of choices. For fix-intent classes, and for discretion and build sequence, `offer_options` is `false`.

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
5. `miss_flag`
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
