# Changelog

All notable changes to this repository are recorded here. Versions follow the scheme in `docs/updating.md`.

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
