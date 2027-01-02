# Changelog

All notable changes to this repository are recorded here. Versions follow the scheme in `docs/updating.md`.

## [0.3.0] - 2027-01-02

### Added
- `failure_rescope`: a system-level reassessment after three failed attempts, requiring an own-words restatement, a verdict on the problem or solution, and what the failures ruled out. It carries no bot miss or penalty; skipping a due reassessment is `miss_flag`.
- `outcome_unverified`: work declared done without proof of the actual outcome.
- `src/history_context.py` and `docs/history-context.md` for querying past interactions and checking reassessments and outcomes.
- 37 classifier fixtures (9 regression, 8 held-out, 20 red-team), 23 reassessment-check fixtures, and eight unit tests.

### Results
- Regression 74/74, red-team 77/77, held-out 72/74 (97.3%), held-out fix-intent 48/48; reassessment checks 23/23.
- Both outside models completed the split review of the fixes and the review of a further fix: when the owner says not to log a miss, a message reporting an unverified outcome is handled independently of sentence order, and a separate miss preserves every matched action.
- All 188 previous classifier fixtures return identical output. The remaining held-out misses are the previously documented H43 and H45.
- Outside-model challenge cost: USD 0.241253 (measured estimate). See `docs/cost.md`.

### Notes
- Human gates and the classifier's output fields are unchanged. This version is held for owner review before any push.

## [0.2.0] - 2027-01-02

### Added
- Governance and effort signals folded into six existing classes: `fact_correction`, `build_sequence`, `why_problem`, `discretion`, `miss_flag` and `shift_left`. Each returns a signal-specific action; compound messages return every matched action. See `docs/ontology.md` §7.
- 55 fixtures: regression 16, held-out 10, red-team 29 (including 5 from the outside challenge). Total: 188.
- Six unit tests for signal-specific actions, every human gate, compound messages, escape hatches, proportional effort, and questions, quotations and negations.

### Changed
- Governance and effort signals are checked after explicit miss flags and before general `shift_left` patterns. This precedence change makes the release a minor version. No existing fixture's output changed.
- Updated the README, citation, methodology, patterns (new window 2027-01-01 to 2027-01-02) and cost documents.

### Results
- Regression 65/65, red-team 57/57, held-out 64/66 (97.0%), held-out fix-intent 44/44. The two remaining held-out misses are the previously documented H43 and H45.
- Original 133 fixtures: 131/133 before and after, with identical output for every fixture.
- Outside-model challenge at medium effort: 2 calls, 12 findings, 5 accepted and fixed, 7 rejected, none disputed. Measured estimated cost USD 0.068903.

### Notes
- Gate rules and the output contract are unchanged. The repository remains private pending owner review.

## [0.1.0] - 2027-01-01

### Added
- Formal write-up of the personal ontology: README, ontology specification, methodology, patterns and expected benefits, rule-creation lifecycle, example cost figures, and a proposed update method.
- Generalized classifier `src/intent_classifier.py` with deployment names moved to `config/example.json`.
- 133 pseudonymized fixtures: regression 49, held-out 56, red-team 28.
- Unit tests and a CI workflow.
- MIT license, citation file, contributing and security notes.

### Included from the source deployment
- The 12 intent classes.
- Frustration signals ("are you serious", "fucking with me" and variants, "do better", "seriously?", interjection "come on"), folded into the miss-flag class rather than added as a separate class. Results after this change: regression 49/49, red-team 28/28, held-out 54/56.

### Notes
- The repository is private pending owner review.
