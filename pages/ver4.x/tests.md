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

## Inception and Elaboration

| Scenario | Exercise | Expected evidence |
| --- | --- | --- |
| T01 · I1 | Trace [A–H]({{ '/ver4.x/uc-001/' | relative_url }}#module-selection) and an unknown version. Compare reordered JSON, a changed seed and a changed option. | Explicit versions for each role. Reject missing references. Reordering alone preserves identity. Changed settings allow new work. |
| T02 · E1 | [Register]({{ '/ver4.x/uc-005/' | relative_url }}) a replay module while busy. Add a comment, change a pin, omit a signature and try incompatible pins across roles. | Existing version for cosmetic changes. New version for changed pins. Keep rejected source separately. A combination conflict leaves both registrations valid. |
| T03 · E1 | Inspect registration and run environments. Disable isolation. Supply invalid settings for two roles. Repeat the same failed configuration. | No execution without isolation. No server imports, database credentials in client code or inherited state. Return all validator messages. Reuse the rejection without pod creation. |
| T04 · E2 | Drop the acknowledgement and resubmit concurrently. At epoch 400 of 1,500 request 1,000, then 2,000. Restart the service with a healthy pod. | One durable ID and attempt. Shorter request returns active progress and a duplicate flag. Larger request gets `BUSY`. Reconnect without a new retry. |
| T05 · E2 | Return two actions instead of three at epoch 1,200. Request 1,199 and 1,200. Separately test a zero score and absent training loss. | No automatic retry for bad output. Failure blocks the threshold and above. The shorter case remains eligible. Preserve zero and null distinctly. |
| T06 · E2 | Evict a worker, attempt a late write, drop the Galera commit reply and interrupt database access. Exercise resource limits and both halt paths. | Fresh attempt at epoch 1, complete history, no partial rows or double commit. Persistence retries preserve the buffer. Only an operator can clear a halt. |
| T07 · E2 | Compare the common prefix of 1,000 and 1,500 epochs at fixed seed. Measure throughput, memory, startup, final commit and socket costs. | Matching common observations for compatible algorithms. No result writes during training. Report sample sizes and ranges to the architecture review. |

## Construction and Transition

| Scenario | Exercise | Expected evidence |
| --- | --- | --- |
| T08 · C1 | Combine all eight selections. Use [UC-006]({{ '/ver4.x/uc-006/' | relative_url }}) after reconnecting. Request 800 epochs with 1,000 and 1,500 already complete. | Correct original source and pins. Select 1,500, preserve its full configuration and return only epochs 1–800 when requested. |
| T09 · C2 | Disconnect a [viewer]({{ '/ver4.x/uc-003/' | relative_url }}), miss an event, pause and resume, deny unauthorized control and race cancellation with completion. | Execution survives viewer loss. [Control]({{ '/ver4.x/uc-004/' | relative_url }}) preserves one terminal outcome and no partial dataset. |
| T10 · T1 | Perform the [delivery rehearsal]({{ '/ver4.x/deployment/' | relative_url }}#delivery-and-recovery-rehearsal), then restore retained records. | Check actual image identities, service access, attempt history, registered versions and results after restoration. |

For each test record revision, runtime, configuration, environment, expected and observed outcome, diagnostics, owner and disposition. Link back to the affected use case. Identify any missing prerequisites before reporting a pass.

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/tests.md)
