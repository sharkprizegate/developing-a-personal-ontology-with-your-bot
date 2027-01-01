# Patterns and expected benefit

Frequencies are classifier hits on the 5,007 owner messages, after manual review removed false hits. They are measured. Benefits are labeled **expected** unless a measurement is cited. No post-deployment measurement of benefit exists yet; the deployment scheduled a review two weeks after go-live.

## 1. Pattern catalogue

| Pattern | Class | Corpus hits | Example (pseudonymized) | Required response |
|---|---|---:|---|---|
| Something looks weird, strange, off or wrong | Anomaly statement | 25 | "The username looked weird." | Check the source of record and correct it; no options |
| Shift left / solve it | Shift left | 27 | "Good shift left. I didn't have to tell you. Hunt it down and let's fix it." | Do the free reversible work; fix one step earlier |
| Named miss | Miss flag | 25 | "Flag this as a miss. Figure out how we don't have that nonsense happening in the future." | Log it, name the earlier cause, tighten the check |
| Frustration | Miss flag (frustration) | 9 literal phrase occurrences (see §2) | "Are you serious? The report is missing again." (synthetic) | Treat as a miss; lead with what was fixed |
| Too many cards, steps or questions | Friction | 12 | "I am getting way too many approval cards." | Stop routine asks; batch real gates |
| Again / still / chasing | Repeat / chase | 16 | "You are, again, ignoring my ask." | Finish the earlier ask; fix the repeat |
| Work handed back | Delegation pushback | 8 | "Can't you do that?" | Do it or route it; don't hand it back |
| Why did this go wrong | Why-question | 66 | "Why is junk being left in my inbox?" | Find and fix the cause; answer in one line |
| Correction of a fact | Fact correction | 107 | "It's 70, not 170" | The owner's fact wins; no reconfirmation |
| What about / should we | Exploratory | 43 | "What about the house slippers?" | Answer and recommend; change nothing |
| Good / fine / approved / do it / this is the way | Approval | 115 | "This is the way" | Proceed within the gates; don't re-ask |
| Bare no | Rejection | 7 | "Nope." | Don't proceed |
| As you see fit | Discretion | 4 | "Tighten as you see fit." | Decide within the gates and report |
| Build, challenge, harden, sandbox | Build sequence | 1 | "Build it. Challenge it. Harden it. Test it in the sand box." | Follow the build path |

Total signal hits in named classes: 465 of 5,007 messages (9.3%). The classifier labeled 4,003 messages `other` and 548 `directive`.

## 2. Frustration phrases

Counted exhaustively across the owner's messages in every bot chat and cross-checked against the local message index.

| Phrase | Occurrences | Chats |
|---|---:|---|
| "fucking with me" | 4 | Chief of Staff bot |
| censored or other variants of that phrase | 0 | none |
| "are you serious" | 1 | Chief of Staff bot |
| "seriously?" | 0 | none |
| "do better" | 3 | Chief of Staff bot 2, Fitness bot 1 |
| "come on" (literal) | 1 | Chief of Staff bot |

One relayed copy of an owner message in another bot's chat was excluded. Two owner messages that define or discuss the signals were excluded from the signal count. Not every occurrence is directed at the bots: one "fucking with me" message refers to the owner's family, and it is a fixture as a negative case. The owner expected one phrase to appear far more often; the exhaustive count is the figure above.

## 3. Cross-cutting patterns

1. **Statement versus question.** The same adjective changes meaning with sentence form. "The username looked weird" is a fix order. "Is this weird?" is a question. "What about X?" is exploratory unless it carries a complaint.
2. **Fix intent forbids options.** When the owner flags a problem, offering choices returns the work to the owner. The classifier sets `offer_options: false` for every fix-intent class.
3. **Repetition is evidence of a miss.** "Again", "still", "asked twice" and "chasing" indicate that an earlier fix did not hold.
4. **Negation and meta-discussion come first.** "Don't shift left" and messages that define a signal must not trigger the signal.
5. **Approval is bounded by gates.** Short approvals move the prior proposal forward but never authorize money, sends, installs, deletions or rule changes.
6. **Tone can be the signal.** Frustration and sarcasm ("Great, another approval card.") carry the same meaning as an explicit miss or complaint.

## 4. Expected benefit

| Benefit | Mechanism | Status |
|---|---|---|
| Fewer clarifying turns | Fix-intent messages get a correction instead of an options question, so the owner does not have to restate the intent | Expected |
| Fewer repeated instructions | Repeat/chase and miss signals require fixing the cause one step earlier | Expected |
| Fewer misses reaching the owner | Miss and frustration signals require logging and a check one step earlier | Expected |
| Fewer approval cards | Friction signals route real gates through one batched decision; the related single-gate rule targets cards per week | Expected. Baseline: 276 cards in the week before, of which 41 were real decisions (deployment audit) |
| Lower per-message interpretation cost | Classification is local and deterministic, zero model tokens per message, instead of the model re-deriving intent from prose rules | Expected; per-run cost measured as zero model tokens |
| Consistent behavior across bots | One shared rule, a generated pointer in each bot file, and a commit check that rejects a missing pointer | Measured mechanically: the sandbox commit check rejected all four tampering cases |
| Recognition accuracy on unseen messages | Held-out score | Measured: 54/56 held-out, 38/38 held-out fix-intent |

## 5. How to tell expected from measured later

At the scheduled review, measure: held-out fix-intent accuracy on newly collected messages; the number of times the owner repeats a shift-left or fix instruction; cards shown to the owner per week against the baseline; and misses logged that were first raised by a frustration signal. Record each as measured, with its window, or leave it marked expected.
