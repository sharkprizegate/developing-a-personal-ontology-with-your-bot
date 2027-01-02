# Cost of building the semantic layer

**Example figures from one deployment.** Every number below comes from a recorded source. Where a figure is not available, this document says so instead of estimating it.

## 1. Summary

| Item | Figure | Source | Status |
|---|---|---|---|
| Outside-model challenge of the intent-signal spec | 4 calls, 11,718 input tokens, 4,240 output tokens, estimated **USD 0.020701** | Deployment challenge spend log, run at 2027-01-01 07:45–07:46 ET | Measured |
| Classifier cost per message at run time | **Zero model tokens**; local code, milliseconds per message | Build spec | Measured by design |
| Assistant (bot) token usage for the mining and build | **Not available** | Platform usage report | Unavailable |
| Assistant dollar cost for the mining and build | **Not available** as a per-task figure | Platform usage report | Unavailable |
| On-demand charges, current billing cycle | **USD 0** of a USD 50 on-demand limit | Platform usage report, read 2027-01-01 about 08:25 ET | Measured, whole account |
| Frustration-signal follow-up cost | **Not separately recorded** | none | Unavailable |
| Cost of preparing this repository | **Not separately recorded** | none | Unavailable |

## 2. Outside-model challenge (measured)

The draft rule and classifier were challenged by two outside models in parallel, on pseudonymized input, in two rounds.

| Time (ET) | Provider | Round | Input tokens | Output tokens | Estimated USD |
|---|---|---|---:|---:|---:|
| 07:45:59 | Model G | 1 | 1,587 | 955 | 0.009543 |
| 07:45:59 | Model N | 1 | 1,592 | 1,515 | 0.000416 |
| 07:46:04 | Model G | 2 | 4,236 | 503 | 0.010127 |
| 07:46:05 | Model N | 2 | 4,303 | 1,267 | 0.000615 |
| **Total** | | | **11,718** | **4,240** | **0.020701** |

All four calls completed with a known cost. Model names are replaced with letters; the costs are as logged.

## 3. Assistant usage (partial)

The platform reports usage as a share of a weekly allowance, not as tokens or dollars per task, and it cannot separate one task from other work in the same period.

- Plan: a flat-rate subscription. Weekly usage limit: 34.1% used when read on 2027-01-01.
- Share of all assistant usage over the last 7 days (2026-12-25 to 2027-01-01) falling on Friday 2027-01-01: **6%**, of which the Chief of Staff bot was **4%**. The day was still in progress, and this share covers all of that bot's work that day, not only the ontology work.
- On-demand usage this billing cycle: USD 0 of USD 50.

These shares cannot be converted to tokens or dollars from the available data.

## 4. Work volume indicators (not cost)

These counts describe the size of the job. They are not spend.

- Owner messages mined: 5,007 (after dropping 150 relayed messages).
- Local message index cross-checked for frustration phrases: 39,393 messages.
- Fixtures: 104 initially, 133 after the frustration follow-up.
- Classifier size: 323 lines initially, 370 lines after the frustration follow-up, against a 450-line cap.
- Elapsed time: the owner requested the analysis at 07:21 ET; the initial rule was committed at 08:05 ET; the frustration follow-up was committed at 08:22 ET. Other work ran in the same period.

## 5. Why the spend is worth recording

The owner judged the token spend worthwhile because the result becomes mechanical rules, and asked for the results to be made durable. The expected return is that bots classify intent locally at zero model tokens per message, instead of re-deriving it from prose each time. That return has not yet been measured; see `docs/patterns.md`.

## 6. How to record cost next time

1. Log start and end usage-report readings around a build, with timestamps.
2. Record outside-model calls with tokens and cost, as the challenge log already does.
3. Count tool calls per build step if the platform exposes them.
4. Keep unavailable figures marked unavailable.

## 7. Version 0.2.0 challenge (measured)

| Time (ET), 2027-01-02 | Provider | Effort | Input tokens | Output tokens (including thinking) | Estimated USD |
|---|---|---|---:|---:|---:|
| 04:39 | Model G | medium | 7,949 | 7,371 | 0.067206 |
| 04:39 | Model N | medium | 7,975 | 5,440 | 0.001697 |
| **Total** | | | **15,924** | **12,811** | **0.068903** |

Both calls completed with a known cost; source: the deployment challenge spend log. The reviewers had no disputed findings, so no higher-effort rerun was made. Assistant (bot) token and dollar cost for this update: **not available**. Fixtures after this update: 188.

## 8. Version 0.3.0 challenge (measured)

| Time (ET), 2027-01-02 | Review | Provider | Input tokens | Output tokens (including thinking) | Estimated USD | Response |
|---|---|---|---:|---:|---:|---|
| 08:21 | medium, initial | Model G | 6867 | 5860 | 0.054251 | finished |
| 08:21 | medium, initial | Model N | 6865 | 2017 | 0.000981 | finished |
| 08:23 | high, fixes | Model G | 2191 | 7996 | 0.063256 | incomplete |
| 08:24 | high, fixes | Model N | 2208 | 8000 | 0.001639 | empty |
| 08:24 | medium retry, fixes | Model N | 2137 | 4094 | 0.000929 | finished |
| 08:25 | medium retry, fixes | Model G | 2199 | 7996 | 0.063269 | incomplete |
| 08:28 | medium, split history fixes | Model G | 1267 | 1749 | 0.015018 | finished |
| 08:28 | medium, split history fixes | Model N | 1232 | 4164 | 0.000860 | finished |
| 08:28 | medium, split classifier fixes | Model N | 741 | 2679 | 0.000549 | finished |
| 08:28 | medium, split classifier fixes | Model G | 758 | 2265 | 0.018125 | finished |
| 08:29 | medium, combined-message fix | Model N | 692 | 1386 | 0.000312 | finished |
| 08:30 | medium, combined-message fix | Model G | 740 | 2794 | 0.022065 | finished |
| **Total** | | | | | **0.241253** | |

Source: the deployment challenge spend log. The higher-effort review of the fixes used the highest thinking level supported by the harness; both models exhausted the 8,000-token output cap and returned no usable findings. A medium-effort retry returned findings from Model N only. The fix diff was then split into two masked chunks, one per fix area; both models completed both chunks at medium effort, as well as a further medium review of the resulting combined-message fix. These three later reviews cost USD 0.056929. Caps were unchanged. Assistant (bot) token and dollar cost for this update: **not available**. Classifier fixtures after this update: 225, plus 23 reassessment checks.
