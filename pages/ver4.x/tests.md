---
title: "Test scenarios · Evidence needed for the rewrite"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-tests
permalink: /ver4.x/tests/
description: "Snake Lab Server 4.x · Unified Process draft for review"
---
{% include ver4-nav.html %}

**Planned, unexecuted.** No result below is a claim about the current server. Use synthetic data and an approved isolated target for Python execution. Preserve the test ID when recording the first observation.

| ID · iteration | Setup and action | Expected observation |
| --- | --- | --- |
| T01 · I1 | Trace [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}) cases A–H and an invalid replacement through the proposed submission and result contracts. | Every valid example identifies three module origins. The invalid replacement produces a refusal with a role and reason, without creating a run. This is a specification review. |
| T02 · E1 | Submit A and B with seed 42 and 20 games against unchanged defaults. Then supply an empty role and a replay object missing the transition parameter. | Only B replaces memory. Invalid requests identify the offending role and create no run. No silent fallback. |
| T03 · E1 | Observe an approved disposable check and a fresh run with synthetic state. Remove isolation availability and repeat. | Same source and runtime identities, no inherited state. No client code loads when isolation is unavailable. No access to unrelated data or service credentials. Confirm bounded resource use and cleanup. |
| T04 · E2 | Lose the acceptance reply, restart the service and retry the same request concurrently under the original key. Change settings under that key, then deliberately repeat with a fresh key. | The retries recover one ID and one pending or executed run. Changed input conflicts. The new key creates an independent run. |
| T05 · E2 | Observe a constant three-value model output, a two-value output on a later run, and a trainer returning no loss. Retrieve outcomes with [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}). | Format alone determines compatibility. Only the wrong shape fails. Partial episodes remain visible. A genuine zero score remains distinct from failure. |
| T06 · E2 | Interrupt a controller after one episode commits. Reconnect and read pages. Simulate a late write from the retired owner. | One copy of each committed episode. No late mutation or silent restart of learning. The affected run has an explicit outcome. |
| T07 · E2 | Measure cold check, startup, per-move exchange, games per minute, peak memory and data volume on representative K3s hardware. Repeat with concurrent runs. | Record sample counts and ranges against the architect's workload target. Missing thresholds leave capacity unresolved. |
| T08 · C1 | Run all eight selections and reuse a filename with changed source. Read results in reverse order with an independent client. | Every role maps to its actual revision. A library outside the published set produces a diagnostic. Two readers may rank the same episodes differently. |
| T09 · C2 | If [UC-003]({{ '/ver4.x/uc-003/' | relative_url }}) and [UC-004]({{ '/ver4.x/uc-004/' | relative_url }}) are retained, disconnect a viewer, try unauthorized control, then race cancellation and completion in both orders. | No viewer dependency or unauthorized change. One terminal result. Completed episodes remain readable. |
| T10 · T1 | Use the [delivery rehearsal]({{ '/ver4.x/deployment/' | relative_url }}) on a verified candidate, then repeat after a controlled restoration. | The approved client retrieves old and new data. Denied requests stay denied. Record the active image identities, storage compatibility and owner assessment. |

## Evidence record

For each execution record the test ID, application revision, runtime and contract versions, environment, input reference, expected and actual result, and disposition. Attach sanitized observations or a link to the owning record. Mark unavailable checks as blocked, name the missing prerequisite and carry the risk into the next review. Report observations back to the relevant use case before revising a design.

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/tests.md)
