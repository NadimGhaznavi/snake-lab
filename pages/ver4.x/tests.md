---
title: "Test model · Evidence for the rewrite"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-tests
permalink: /ver4.x/tests/
description: "Snake Lab Server 4.x · Unified Process Inception review"
---
{% include ver4-nav.html %}

**Acceptance scenarios.** These are planned checks for the proposed implementation. Existing server and publication tests cannot demonstrate the new execution architecture. Use synthetic inputs in an isolated environment.

## T01 paper review

I2 traced the following cases against [module identity]({{ '/ver4.x/uc-006/' | relative_url }}#catalogue-model) and [admission]({{ '/ver4.x/uc-001/' | relative_url }}#duplicate-detection). These are worked expectations. [I3]({{ '/ver4.x/tests/' | relative_url }}#executable-admission-examples) checks the selection rules separately.

Assume the built-in model, memory and trainer each have version 1. The only client versions are model 12, replay 8 and trainer 21. Keep seed 42, 1,500 epochs and all other compatible settings fixed. Begin each selection with an idle service and no prior match.

| Case | Model | Replay | Trainer | Roles replaced |
| --- | --- | --- | --- | --- |
| A | 1 | 1 | 1 | None |
| B | 1 | 8 | 1 | Replay |
| C | 12 | 8 | 21 | All |
| D | 12 | 1 | 1 | Model |
| E | 1 | 1 | 21 | Trainer |
| F | 12 | 8 | 1 | Model and replay |
| G | 12 | 1 | 21 | Model and trainer |
| H | 1 | 8 | 21 | Replay and trainer |

All eight selections are distinct. Moving from A to B changes only memory. For each case the three stored references must reproduce the row when read through UC-002 and UC-006. Substitute model 8 in B and the request fails because only replay 8 exists. Omit the model and it also fails. Neither case silently selects model 1.

### Matching on paper

Start with B completed unless the first column says otherwise. Vary one input at a time.

| Prior state and request | Expected outcome | Rule |
| --- | --- | --- |
| Reorder object keys in B | Return B, no new run | D-09, D-11 |
| Change seed to 43 or change a nested replay option separately | Each can start new work | D-10, D-62 |
| Completed at 1,000 and 1,500, request 800 | Return the 1,500 ID. Reading 1–800 leaves the recorded budget unchanged. | D-18, D-65 |
| Only active at 400 of 1,500, request 1,000 | Same ID, no queued work or experimental rows | D-19, D-34 |
| That run later fails at 1,200, read its ID | Diagnostic only. No rows even for 1–1,000. | D-14, D-19 |
| After that failure, submit 1,000 or 1,199 with the slot free and no stored success | New ID, epoch 1 for either independent case | D-17, D-25 |
| After that failure, request 1,200 or 1,501 | Recorded client error. No restart. | D-24, D-25 |
| Validation rejected exactly 1,500 before training, now request 1,499 | No failure threshold. Reassess the changed configuration. | D-69 |
| Completed with score zero and no applicable loss | Score 0 and null loss survive retrieval | D-52 |

**Finding.** The [longer match]({{ '/ver4.x/uc-001/' | relative_url }}#when-a-longer-match-fails) distinguishes the ID a client observes from the data it ultimately needs. Repeat these paths in T04–T05. T07 must independently check that changing only the total budget preserves common epochs.

## Executable admission examples

Run `venv/bin/python -B -m unittest tests.test_up_admission -v`. The [cases](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_up_admission.py) execute the [decision model]({{ '/ver4.x/implementation/' | relative_url }}#the-admission-prototype) for T01 and parts of T04, T05 and T08. They exercise each A–H selection twice and check the returned ID. A missing version or a replay version supplied as a model fails before matching.

| Stored or active work | Observation to check |
| --- | --- |
| S completed 1,000 and L is active for 1,500 | S satisfies 800 immediately. A larger uncovered request cannot take the slot. |
| L completes | Both history orders select L for 800. An uncovered 1,501 can proceed with a free slot. |
| Only L is active, then fails at 1,200 | A 1,000 request follows L while active. On resubmission, 1,199 can proceed and 1,200 returns the failure with the duplicate flag. |
| L was rejected by validation | Only the exact configuration, including budget, returns that rejection. |
| Service halted | A completed match remains accessible. New work cannot reserve the slot. |

The examples supply records directly. Storage, client access, diagnostic payloads, concurrency and pod execution still need integrated tests.

## Inception and Elaboration

| Scenario | Exercise | Expected evidence |
| --- | --- | --- |
| T01 · I1–I3 | Trace [A–H]({{ '/ver4.x/uc-001/' | relative_url }}#module-selection) and an unknown version. Compare reordered JSON, a changed seed and a changed option. | Explicit versions for each role. Reject missing references. Reordering alone preserves identity. Changed settings allow new work. |
| T02 · E1 | [Register]({{ '/ver4.x/uc-005/' | relative_url }}) a replay module while busy. Add a comment, change a pin, omit a signature and try incompatible pins across roles. | Existing version for cosmetic changes. New version for changed pins. Keep rejected source separately. A combination conflict leaves both registrations valid. |
| T03 · E1 | Inspect registration and run environments. Disable isolation. Supply invalid settings for two roles. Repeat the same failed configuration. | No execution without isolation. No server imports, database credentials in client code or inherited state. Return all validator messages. Reuse the rejection without pod creation. |
| T04 · E2 | Drop the acknowledgement and resubmit concurrently. At epoch 400 of 1,500 request 1,000, then 2,000. Restart the service with a healthy pod. | One durable ID and attempt. Shorter request returns active progress and a duplicate flag. Larger request gets `BUSY`. Reconnect without a new retry. |
| T05 · E2 | Return two actions instead of three at epoch 1,200. Request 1,199 and 1,200. Separately test a zero score and absent training loss. | No automatic retry for bad output. Failure blocks the threshold and above. The shorter case remains eligible. Preserve zero and null distinctly. |
| T06 · E2 | Evict a worker, attempt a late write, and drop a commit reply. Exercise resource limits and exhaust execution retries. | Fresh attempt at epoch 1, complete history, no partial rows or double commit. Persistence retries preserve the buffer. Only an operator can clear a halt. |
| T07 · E2 | Compare the common prefix of 1,000 and 1,500 epochs at fixed seed. Measure throughput, memory, startup, final commit and socket costs. | Matching common observations for compatible algorithms. No result writes during training. Report sample sizes and ranges to the architecture review. |

## Construction and Transition

| Scenario | Exercise | Expected evidence |
| --- | --- | --- |
| T08 · C1 | Combine all eight selections. Use [UC-006]({{ '/ver4.x/uc-006/' | relative_url }}) after reconnecting. Request 800 epochs with 1,000 and 1,500 already complete. | Correct original source and pins. Select 1,500, preserve its full configuration and return only epochs 1–800 when requested. |
| T09 · C2 | Disconnect a [viewer]({{ '/ver4.x/uc-003/' | relative_url }}), miss an event, pause and resume, deny unauthorized control and race cancellation with completion. | Execution survives viewer loss. [Control]({{ '/ver4.x/uc-004/' | relative_url }}) preserves one terminal outcome and no partial dataset. |
| T10 · T1 | Perform the [delivery rehearsal]({{ '/ver4.x/deployment/' | relative_url }}#delivery-and-recovery-rehearsal), then restore retained records. | Check actual image identities, service access, attempt history, registered versions and results after restoration. |

For each test record revision, runtime, configuration, environment, expected and observed outcome, diagnostics, owner and disposition. Link back to the affected use case. Identify any missing prerequisites before reporting a pass.

## Recovery test procedures

**Design evidence only.** For T06 start with simulation S, budget 1,500, current attempt 1 and no experimental rows. Run each case independently. Check both the client reply and the underlying effect. The [decision table]({{ '/ver4.x/design/' | relative_url }}#reconciling-an-uncertain-outcome) explains which outcome is authoritative.

| Case | Event to arrange | Client observation | Independent observation |
| --- | --- | --- | --- |
| T06a | Restart the server at epoch 400 with a healthy pod. | S continues. | Same pod and attempt. No retry charged. |
| T06b | Lose that worker. Send a late completion after attempt 2 takes ownership. | S restarts at 1 and eventually returns one complete dataset. | Two attempts. No successful write by 1. A read of 350–450 returns 101 epochs from 2. |
| T06c | Break the response after committing the final transaction. | S is completed on reconnect. | One dataset, 1,500 distinct ordinals and one successful attempt. No new execution. |
| T06d | Interrupt before commit with the buffer intact. | S stays pending until commit is confirmed. | No partial result. Persistence retries retain the attempt and the execution retry count. |
| T06e | Lose both the database connection and the buffer. | No confirmed success or replacement until the outcome is known. | Exercise both possible commit outcomes. Only a proven absence allows fresh computation. |
| T06f | Exhaust the configured execution retries through repeated worker loss. | New work is halted. A normal resume cannot clear the halt. | Verify the attempt count and cause of the halt. Confirm that [operator recovery]({{ '/ver4.x/deployment/' | relative_url }}#operator-recovery-scenario) checks ownership before reopening admission. |

## Cross checks for related use cases

- **T02 · Registration race.** Submit equivalent source concurrently. Expect one stored version, one new response and one duplicate. Rejected source remains without a selectable reference.
- **T08 · Provenance.** Complete S for 1,000 and S2 for 1,500. A fresh 1,000 request selects S2. A direct read of S returns S, including its original references and summary. A module query returns the exact original file.
- **T09 · Control race.** Exercise both orders of [cancellation and completion]({{ '/ver4.x/uc-004/' | relative_url }}#cancellation-during-the-final-write). Verify the stored outcome after dropping the reply. A delayed old event must never make a viewer treat a retired attempt as current.

## A comparison that can detect a bad assumption

**T07 refinement · R1.** Running the 1,500-epoch case first and then requesting 1,000 through normal admission can return the same stored simulation twice. Comparing those values would prove nothing about D-64.

1. Start with no matching record. Run 1,000 first and preserve its ID. Request 1,500 next. D-16 requires fresh computation from epoch 1. Confirm two different IDs and two distinct successful executions.
2. Hold all module references, settings except total epochs, runtime, resolved packages and hardware conditions fixed. Include an independent same-budget baseline in a separate empty test environment to detect uncontrolled variation.
3. Read the original shorter ID directly. Compare its 1,000 epochs with epochs 1–1,000 of the longer ID, including seeds, outcomes, exploration counts, scores, steps, reward and applicable loss. Record the first divergence and both environment identities. Treat missing and zero separately.
4. Exercise a controlled example where an algorithm depends on the total budget. Expect the comparison to expose the difference. This negative case tests the check itself.
5. Finally repeat the shorter request through normal admission. Verify reuse of the longer ID as a separate observation. Retain evidence of both original datasets.

A mismatch calls for investigation of the environment and client assumptions. One passing pair does not demonstrate independence for arbitrary Python. Review [R1 and R6]({{ '/ver4.x/iterations/' | relative_url }}#risk-list) before claiming cross-runtime equivalence.

## Local prefix experiment

**I3 · T07, R1 and R6.** From the checkout run `venv/bin/python -B scripts/check_epoch_prefix.py`. The [runner](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/check_epoch_prefix.py) loads the [small Transformer example](https://github.com/NadimGhaznavi/snake-lab/blob/main/examples/transformer-epsilon.json) and changes only the budget between independent processes. Use `--short 2 --long 3` for a quick check. No database, deployment or client session is required.

| Comparison | Question | What invalidates a conclusion |
| --- | --- | --- |
| 1,000 against a repeat of 1,000 | Does this baseline repeat under the same conditions? | Any difference prevents attributing a change solely to the budget. |
| 1,000 against the first 1,000 of 1,500 | Did changing the budget affect any field? | A single different measurement warrants investigation, even when scores agree. |
| Synthetic schedule based on the fraction of the budget | Can the checker catch a deliberate D-64 violation? | [The test](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_epoch_prefix.py) must report the first epoch and both different exploration values. |

The runner checks the full length and numbering of each run, compares exact field values and reports differences per field and the first mismatch. A mismatch returns a nonzero exit status. Timings cover the simulator loop including setup. Peak resident memory on Linux covers the worker process. Neither includes a 4.x sidecar. See [the planned integrated comparison]({{ '/ver4.x/tests/' | relative_url }}#a-comparison-that-can-detect-a-bad-assumption).

## Observed prefix results

**I3 · Local evidence, 26 December 2026.** The [recorded report](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/i3-epoch-prefix.json) came from the [runner](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/check_epoch_prefix.py) as committed in `613b579` against the 4.0.1 simulator. The source example specifies 500 epochs. The three runs below override that value. Each ran alone in a fresh process on the same Linux host with seed 1970, Python 3.13.5, Torch 2.8.0+cpu, one Torch computation thread and four interop threads.

| Run | Epochs | Moves | Simulator time | Peak worker RSS | Exact comparison with first run |
| --- | --- | --- | --- | --- | --- |
| Short | 1,000 | 220,134 | 87.41 s | 301.4 MiB | Reference |
| Long | 1,500 | 359,798 | 139.99 s | 300.3 MiB | 1,000 of 1,000 matched |
| Repeat | 1,000 | 220,134 | 87.02 s | 309.4 MiB | 1,000 of 1,000 matched |

All ten recorded fields agreed at every compared ordinal. These include the derived seed and nullable training loss. The same-budget control repeated, and the longer run preserved the shared prefix in this sample. The [synthetic schedule and archived data](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_epoch_prefix.py) both produced the expected differences. The [admission examples]({{ '/ver4.x/tests/' | relative_url }}#executable-admission-examples) passed separately at `eb9d037`.

**Limits.** The report contains inputs, counts, timings and comparison results. Re-run the experiment for fresh observations. The check uses the existing built-ins and one seed. It does not exercise a 4.x registration, ID, sidecar or commit. D-64 remains the client's obligation. E2 must repeat T07 through the actual service with registered modules, the proposed execution context and a deliberate budget-dependent implementation.

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/tests.md)
