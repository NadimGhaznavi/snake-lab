# Test scenarios · Evidence needed for the rewrite

[Iteration plan](iterations.md) · [Analysis](analysis.md) · [Design](design.md) · [Deployment](deployment.md)

**Planned, unexecuted.** No result below is a claim about the current server. Use synthetic data and an approved isolated target for Python execution. Preserve the test ID when recording the first observation.

| ID · iteration | Setup and action | Expected observation |
| --- | --- | --- |
| T01 · I1 | Give [UC-001](UC-001.md) A and B to Astra and an independent client author. Record assumptions, correction attempts and token counts. | Both can describe the same selection. Identify ambiguities, missing inputs and cost uncertainty. No server execution required. |
| T02 · E1 | Submit A and B with seed 42 and 20 games against unchanged defaults. Then supply an empty role and a replay object missing the transition parameter. | Only B replaces memory. Invalid requests identify the offending role and create no run. No silent fallback. |
| T03 · E1 | Observe an approved disposable check and a fresh run with synthetic state. Remove isolation availability and repeat. | Same source and runtime identities, no inherited state. No client code loads when isolation is unavailable. No access to unrelated data or service credentials. Confirm bounded resource use and cleanup. |
| T04 · E2 | Lose the acceptance reply, restart the service and retry the same request concurrently under the original key. Change settings under that key, then deliberately repeat with a fresh key. | The retries recover one ID and one pending or executed run. Changed input conflicts. The new key creates an independent run. |
| T05 · E2 | Observe a constant three-value model output, a two-value output on a later run, and a trainer returning no loss. Retrieve outcomes with [UC-002](UC-002.md). | Format alone determines compatibility. Only the wrong shape fails. Partial episodes remain visible. A genuine zero score remains distinct from failure. |
| T06 · E2 | Interrupt a controller after one episode commits. Reconnect and read pages. Simulate a late write from the retired owner. | One copy of each committed episode. No late mutation or silent restart of learning. The affected run has an explicit outcome. |
| T07 · E2 | Measure cold check, startup, per-move exchange, games per minute, peak memory and data volume on representative K3s hardware. Repeat with concurrent runs. | Record sample counts and ranges against the architect's workload target. Missing thresholds leave capacity unresolved. Separate runtime cost from Codex tokens. |
| T08 · C1 | Run all eight selections and reuse a filename with changed source. Read results in reverse order with an independent client. | Every role maps to its actual revision. A library outside the published set produces a diagnostic. Two readers may rank the same episodes differently. |
| T09 · C2 | If [UC-003](UC-003.md) and [UC-004](UC-004.md) are retained, disconnect a viewer, try unauthorized control, then race cancellation and completion in both orders. | No viewer dependency or unauthorized change. One terminal result. Completed episodes remain readable. |
| T10 · T1 | Use the [delivery rehearsal](deployment.md) on a verified candidate, then repeat after a controlled restoration. | The approved client retrieves old and new data. Denied requests stay denied. Record the active image identities, storage compatibility and owner assessment. |

## Evidence record

For each execution record the test ID, application revision, runtime and contract versions, environment, input reference, expected and actual result, and disposition. Attach sanitized observations or a link to the owning record. Mark unavailable checks as blocked, name the missing prerequisite and carry the risk into the next review. Report observations back to the relevant use case before revising a design.
