# Developing a Personal Ontology with Your Bot

**A method for turning one person's recurring conversational signals into a tested, machine-checkable semantic layer for a team of assistant bots.**

Version 0.3.0 (2027-01-02). Status: private draft for owner review.

## Abstract

People who work with assistant bots develop shorthand: a remark that something "looked weird", a terse "shift left", a flat "No." Each phrase carries an instruction about *how* to respond, not only *what* to do. When bots misread that shorthand, the person repeats themselves, answers questions the bots could have answered, or approves routine steps. This repository documents a method that treats those phrases as a small, explicit ontology of interaction intents. The owner's own messages are mined across every bot, grouped into intent classes, labeled, split into tuning, held-out and adversarial sets, encoded as a deterministic classifier, challenged by outside models, and wired into the rule set and its commit checks. In the deployment studied here, 5,007 owner messages yielded 12 intent classes (later extended with frustration signals folded into the miss class). Version 0.3.0 has 14 intent classes and scored 74/74 on regression cases, 77/77 on red-team cases and 72/74 on held-out cases (97.3%), with 48/48 on held-out fix-intent cases. Classification costs zero model tokens per message.

## Motivation

The work began when the owner flagged an odd username, received options instead of a correction, and then had to explain that a statement that something "looks strange" means *fix it*, while a "what about X?" question is exploratory. The owner asked for an analysis of their interactions around problems, said "my pattern is mechanical", and asked for the analysis to run across all bots. Because the mining consumed a significant amount of model usage, the owner asked for the results to be made durable as a formal, anonymized record of the semantic layer and ontological backdrop of the interactions.

## What "personal ontology" and "semantic layer" mean here

- **Personal ontology.** A small, explicit set of intent classes that describe what one person means by recurring phrases, each with a definition, trigger patterns, counter-examples, the required bot behavior, and precedence over other classes. It is personal because the classes and triggers are induced from one person's own messages, not from a general intent taxonomy.
- **Semantic layer.** The operational layer that sits between the owner's message and the bot's reply: normalize the text, classify it, attach the required action, decide whether options may be offered, and decide whether the action touches a human gate (money, outside sends, installs, deletions, rule changes).
- **Ontological backdrop.** The surrounding rules that give each class its meaning in practice: which actions stay human-gated, how rules are proposed and retired, and how conflicting rules are detected.

The ontology is deliberately narrow. It covers problem signals, fix instructions, corrections, questions, approvals and rejections. It does not model the owner's tasks, preferences or domain knowledge.

## Repository layout

```
README.md                 this overview
CITATION.cff              citation metadata
LICENSE                   MIT
CHANGELOG.md              versions and pending items
CONTRIBUTING.md           how to propose a class or fixture
SECURITY.md               how masking and the leak gate work
config/example.json       deployment names (bot aliases, install hosts) kept out of code
src/intent_classifier.py  generalized deterministic classifier
src/history_context.py    query past interactions; check reassessments and outcomes
tests/                    unit tests and pseudonymized fixtures
docs/ontology.md          formal spec of each intent class
docs/methodology.md       corpus mining, labeling, splits, red-teaming, metrics, validity
docs/patterns.md          observed patterns, frequencies, expected vs measured benefit
docs/rule-creation.md     from signal to standing rule, gates, conflict control
docs/cost.md              example spend figures from one deployment
docs/updating.md          proposed method for keeping the ontology current
docs/history-context.md   reassessing a problem from recorded interactions
.github/workflows/tests.yml  CI
```

## Quick start

Requires Python 3.10 or newer and no third-party packages.

```bash
python3 src/intent_classifier.py classify "The username looked weird."
python3 src/intent_classifier.py classify "What about the house slippers?" --json
python3 src/intent_classifier.py selftest
python3 -m unittest discover -s tests -v
```

Example output:

```
anomaly_fix | Check the flagged item against its source of record and correct it within the gates; do not offer options; tell the owner what was fixed.
```

To adapt the classifier to another deployment, copy `config/example.json`, list the names the owner uses for their bots (`bot_aliases`) and any host names whose setup counts as an install (`install_hosts`), and pass `--config`.

## Results

Example figures from one deployment, measured on pseudonymized fixtures in `tests/fixtures/cases.json`.

| Version | Regression | Red-team | Held-out | Held-out fix-intent |
|---|---|---|---|---|
| 12 classes (initial) | 40/40 | 18/18 | 44/46 (95.7%) | 30/30 as recorded in the source change log |
| 12 classes + frustration folded into miss flag (0.1.0) | 49/49 | 28/28 | 54/56 (96.4%) | 38/38 |
| 12 classes + governance and effort signals (0.2.0) | 65/65 | 57/57 | 64/66 (97.0%) | 44/44 |
| 14 classes + reassessment and outcome checks (0.3.0, current) | 74/74 | 77/77 | 72/74 (97.3%) | 48/48 |

Version 0.1.0 on the 0.2.0 combined fixtures scored regression 51/65, red-team 50/57 and held-out 54/66. On the 133 original fixtures, version 0.2.0 returns exactly the same output as 0.1.0.

Before the frustration patterns were added, the same combined fixtures scored regression 44/49, red-team 22/28 and held-out 50/56.

The two held-out misses are known and documented: a dismissed "Weird. Whatever" read as a directive, and a future-tense "we will solve it entirely" not read as an acknowledgement. The review floor for held-out accuracy is 80%.

A recount of the initial held-out set finds 34 cases whose expected label is one of the eight fix-intent classes, all 34 classified correctly. The source record reports 30/30 for that set; the difference is a counting-definition difference that this repository has not resolved, so both figures are shown.

## Limitations

- One owner, one bot team, one language. The triggers reflect one person's phrasing and will not transfer unchanged.
- The classifier is rule-based and deterministic. It is auditable, but it misses paraphrases that no pattern covers.
- Labels were assigned by the bot team that built the classifier, with the owner's later clarifications as the authority. There was no independent second annotator and no inter-annotator agreement measure.
- Benefits in `docs/patterns.md` are mostly **expected**, not measured. The deployment scheduled a review for two weeks after go-live.
- Cost figures are partial: outside-model challenge costs are recorded in dollars and tokens, but the platform reports assistant usage only as shares of a weekly allowance, not as tokens or dollars per task.

## Citation

See `CITATION.cff`. Suggested citation: *Developing a Personal Ontology with Your Bot*, version 0.3.0, 2027.

## License

MIT. See `LICENSE`.
