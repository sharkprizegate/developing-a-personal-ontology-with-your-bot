# Methodology

## 1. Research question

Can one person's recurring problem and intent signals be captured as a small set of explicit classes that a deterministic classifier recognizes accurately on unseen messages, and can those classes be turned into rules that every bot follows?

## 2. Corpus

- **Source:** the owner's own messages in the chief-of-staff chat and in each specialist bot chat, read together with the bot reply before each message and the owner's next message. Supporting records: the miss log and bot lesson rows.
- **Size:** 5,157 owner messages were collected; 150 relayed messages (text forwarded by another bot or job) were dropped, leaving **5,007 owner messages**.
- **Window:** 2026-10-21 through 2027-01-01 for the class counts. The later frustration count was cross-checked against a local message index of 39,393 messages from 2026-08-12 through 2027-01-01.
- **Distribution by chat (owner messages, relayed excluded):**

| Chat role | Owner messages |
|---|---:|
| Chief of Staff bot | 3,504 |
| Fitness bot | 798 |
| Infrastructure bot | 295 |
| Purchasing bot | 262 |
| Career bot | 30 |
| Research bot | 30 |
| Specialist bot | 28 |
| Admin bot | 21 |
| Household bot | 20 |
| Contacts bot | 10 |
| Books bot | 9 |
| **Total** | **5,007** |

The corpus itself is private and is not included in this repository.

## 3. Mining

1. Extract owner messages and drop relayed ones.
2. Collect candidate phrases around problems, repetition, corrections and instructions (for example "weird", "shift left", "again", "why", "No.").
3. Group candidates by the response the owner expected, using the bot reply before the message and the owner's next message to see whether the first response satisfied the owner.
4. Review classifier hits by hand and drop false hits, such as relayed job loads and conversational uses ("Strange times.").
5. Record the owner's explicit clarifications as labeling rules. Two mattered most: a statement that something "looks strange" means fix it, and a "what about X" question is exploratory unless it carries a complaint.

## 4. Labeling

- Each fixture is one owner message (or a synthetic message for adversarial cases) with one expected class.
- Labels follow the owner's stated meaning, not the surface form. For example, "Could we fix the broken login?" is a fix request even though it is phrased as a question.
- Messages in which the owner defines or discusses a signal are labeled `other`, so that talking about a signal is not treated as using it.
- Fixtures record their origin only as a chat role, or as `synthetic` or `challenge review`. Message ids and chat positions were removed.

## 5. Splits

| Split | Purpose | Initial | Current |
|---|---|---:|---:|
| Regression | Tuning set; must pass completely | 40 | 74 |
| Held-out | Scored after tuning; review floor 80% | 46 | 74 |
| Red-team | Adversarial and challenge-derived cases; must pass completely | 18 | 77 |
| **Total** | | **104** | **225** |

Of the 133 cases in version 0.1.0, 97 are real owner messages and 36 are synthetic or challenge-derived. Version 0.2.0 adds 55 cases: 11 excerpts of real owner messages (some from the same compound messages) and 44 synthetic or challenge-derived cases, for 108 real and 80 synthetic or challenge-derived cases in total. The 10 new held-out cases were written before the new patterns were implemented; none was moved to regression. Each of the governance and effort signals has only one or two real owner messages, so their coverage needs review against new owner messages. The held-out set was drawn before the final tuning pass and scored afterwards. Because the same team built and labeled the sets, the held-out score is a check against overfitting to the tuning cases, not an independent evaluation.

Version 0.3.0 adds 37 classifier cases: 9 regression, 8 held-out and 20 red-team. Four regression cases are excerpts of real owner messages; the other added cases are synthetic or challenge-derived. By the `origin` field, the 225 current classifier cases are 109 from chat roles and 116 synthetic or challenge-derived. A recount of version 0.2.0 gives 105 and 83, rather than the 108 and 80 stated above for that version.

A separate file, `tests/fixtures/reassessment.json`, contains 23 synthetic checks of history queries, reassessments and outcomes: 5 regression, 3 held-out and 15 red-team. The default self-test and the unit tests run both files. The new held-out cases were written before implementation.

## 6. Red-teaming and challenge

- **Outside challenge:** two outside models reviewed the draft rule and classifier in parallel, on pseudonymized input, over two rounds. Findings were arbitrated one by one. Accepted findings included checking negated signals before every class, stating that a free reversible fix never includes a gated action, applying gates when work is routed to another bot, treating a question that asks for a fix as a fix, and limiting an acknowledgement to proceeding inside the gates. One proposal, splitting compound sentences into clauses, was rejected.
- **Red-team fixtures:** sarcasm ("Great, another approval card."), negated signals, gated actions attached to fix signals, questions about gated actions, and frustration phrases used positively or about third parties.
- **Enforcement test:** in an isolated sandbox copy, a valid change passed the commit check, and the check rejected a removed bot pointer, a commented-out shared rule section, an altered pointer, and deletion of the checker.

For version 0.2.0, the same two outside models reviewed the masked diff in one parallel round at medium effort. They raised 12 findings and had no disputed findings. Five were accepted and fixed; seven were rejected with reasons. There was no escalation.

For version 0.3.0, two outside models raised 12 findings at medium effort, with none disputed. Accepted findings were fixed: escalation without reassessment, missing outcome-status field, default metadata for a valid rescope, detection of a skipped re-evaluation, and preserving a separate explicit miss. The higher-effort review of those fixes returned no usable results because both models reached the output cap. A medium retry completed for one model only; its three findings were rejected with reasons. The fix diff was then split into two masked chunks by fix area, and both models completed each chunk at medium effort. Two findings about combined messages were fixed, and both models reviewed that further fix.

## 7. Metrics

- **Accuracy per split:** exact class match, plus the gate flag where a fixture specifies it.
- **Fix-intent accuracy:** accuracy on held-out cases whose expected class is a fix-intent class. This is the deployment's value metric, because offering options when the owner wants a fix is the failure that started the work.
- **Pass criteria:** regression and red-team must be 100%; held-out must be at least 80%.
- **Review metric (planned):** the share of the owner's fix-intent messages that get a fix or a gated relay instead of an options question, re-measured at the scheduled review. The demotion rule: if held-out fix-intent accuracy falls below 80%, or the audit finds no reduction in the owner having to repeat "shift left", demote the classifier to an audit-only report and keep the written rule.

## 8. Results

| Version | Regression | Red-team | Held-out | Held-out fix-intent |
|---|---|---|---|---|
| 12 classes | 40/40 | 18/18 | 44/46 (95.7%) | 30/30 (source record) |
| + frustration in miss flag | 49/49 | 28/28 | 54/56 (96.4%) | 38/38 |
| + governance and effort signals (0.2.0) | 65/65 | 57/57 | 64/66 (97.0%) | 44/44 |
| + reassessment and outcome checks (0.3.0) | 74/74 | 77/77 | 72/74 (97.3%) | 48/48 |

Known held-out misses: H43, a dismissed "Weird. Whatever" read as a directive; H45, future-tense "we will solve it entirely" not read as an acknowledgement.

## 9. Threats to validity

- **Single subject.** All data comes from one owner. Frequencies and phrasings are personal.
- **Annotator dependence.** The builders labeled the fixtures. The owner's clarifications settle disputes, but no second annotator scored the corpus.
- **Small classes.** Build sequence (1 corpus hit), discretion (4) and rejection (7) have few examples; frustration phrases total 9 literal occurrences. Accuracy on these classes is weakly supported.
- **Rule-based coverage.** Patterns encode observed phrasing. New phrasings of the same intent will be missed until added.
- **Held-out reuse.** After the frustration follow-up, the combined held-out set includes new cases; repeated looks at held-out cases weaken them as an unseen test.
- **Counting definitions.** The source record's held-out fix-intent count (30/30) differs from a recount of held-out cases labeled with a fix-intent class (34/34). Both are reported.
- **Corpus drift.** The owner's phrasing changes as the bots improve; a signal that disappears may mean the problem was fixed or the owner gave up saying it.
