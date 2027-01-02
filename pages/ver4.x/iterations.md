---
title: "Iteration plan · From review to evidence"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-iterations
permalink: /ver4.x/iterations/
description: "Snake Lab Server 4.x · Unified Process Elaboration E2"
---
{% include ver4-nav.html %}

**Elaboration E3 · Integrate BMOps Spruce.** I1 established [75 decisions]({{ '/ver4.x/decisions/' | relative_url }}). I2 traced them through the models. I3 tests the assumptions behind matching and measurement with [local experiments]({{ '/ver4.x/tests/' | relative_url }}#local-prefix-experiment). The architect concurred with the Life Cycle Objectives assessment after I3 and authorized E1. E1 demonstrated module registration and replacement. E2 demonstrated admission and recovery with disposable databases. E3 connects the owner to the approved attempt service. Live verification remains open.

## Inception

### Why build this service

Ax3l needs to vary one learning algorithm without maintaining a separate Snake Lab fork for each experiment. Today a client can change configured settings. The proposed catalogue extends that ability to learning code. The payoff is a reproducible record of what ran and reuse of already completed work. The principal costs are isolated Python environments, dependency setup, permanent storage and recovery of interrupted work.

Success for the researcher means being able to change only replay memory, recover the precise versions and measurements of both runs from a new connection, and distinguish a failed implementation from an unsuccessful learning strategy. The [worked example]({{ '/ver4.x/' | relative_url }}#a-baseline-and-one-change) and [paper review]({{ '/ver4.x/tests/' | relative_url }}#t01-paper-review) specify that outcome. The [initial estimate]({{ '/ver4.x/iterations/' | relative_url }}#project-estimate) uses engineering effort and a measured example. Ax3l research time saved is the intended benefit. No revenue target or delivery date has been agreed.

### Use case priorities

The proposed order reflects architectural exposure. This ranking does not change the six use cases or turn a proposed control into an accepted requirement.

| Priority | Capability | Why it matters | Review |
| --- | --- | --- | --- |
| 1 | [UC-005]({{ '/ver4.x/uc-005/' | relative_url }}) and [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}) · Register and run | The experiment depends on immutable identity, compatible dependencies and isolation. | T01–T04 |
| 1 | [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}) · Recover results | Ax3l must never consume a partial result or mistake failure for zero. | T04–T08 |
| 2 | [UC-006]({{ '/ver4.x/uc-006/' | relative_url }}) · Trace source | A reviewer must identify exactly which revision produced the run. | T02, T08 |
| 2 | [UC-003]({{ '/ver4.x/uc-003/' | relative_url }}) · Observe | Lost or late events must not change execution or misidentify an attempt. | T09 |
| 3 | [UC-004]({{ '/ver4.x/uc-004/' | relative_url }}) · Control | Cancellation affects ownership even if interactive controls are deferred. Review the race early. | T06, T09 |

### Risk list

All entries remain open until their evidence is reviewed. Owners below indicate proposed responsibility for obtaining the observation.

| Risk and priority | Impact | Owner and next observation | If the assumption fails |
| --- | --- | --- | --- |
| R1 · Critical · A longer run can give different early measurements | A duplicate can silently answer the wrong experiment. | Ax3l and Snake Lab, T07. [One local baseline matched]({{ '/ver4.x/tests/' | relative_url }}#observed-prefix-results). Repeat with client modules on the deployment runtime. | Quarantine the comparison and review D-16, D-25 and D-64 before reuse. |
| R2 · Critical · Uncertain ownership after failure | Two writers or two running workers can corrupt the outcome. | Snake Lab and BMOps, [T06]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures). Lose the commit reply and present a stale writer. | Hold the slot until ownership and commit outcome are established. |
| R3 · Critical · Dependency execution escapes intended isolation | Supplied code could reach infrastructure or unrelated data. | BMOps, T03. Demonstrate checks and execution without service credentials, uncontrolled access or inherited state. | Block supplied execution when the required boundary is unavailable. |
| R4 · Significant · Learning code can change the game inside its process | Measurements can misrepresent the experiment. | Ax3l reviews submitted code. Snake Lab documents the trust assumption under D-48. | Exclude unreviewed code from the campaign and reassess process separation if independent scoring is needed. |
| R5 · Significant · Buffer or commit exceeds available capacity | Lost work, long slot occupancy or repeated failure. | Snake Lab, T07. Measure sidecar peak memory, startup and final transaction costs against the baseline. | Revise resource allocation or the design before accepting the workload. |
| R6 · Significant · A runtime change alters the same declared experiment | Historical results might no longer be comparable. | Catalogue and runtime owners, T02 and T08. [Archived losses differed]({{ '/ver4.x/analysis/' | relative_url }}#evidence-from-identical-configurations). Compare runtime records across revisions. | Bring cross-runtime matching back to review. No new identity dimension has been approved. |

### Life Cycle Objectives

| Criterion | Current assessment |
| --- | --- |
| Scope and value | The client boundary, desired experiment and explicit deferrals are documented. Operator recovery needs an agreed entry point. |
| Key requirements | [T01]({{ '/ver4.x/tests/' | relative_url }}#executable-admission-examples) exercises eight selections and the threshold cases in a local decision model. Supplementary requirements still need workload targets. |
| Candidate architecture | Five [architectural views]({{ '/ver4.x/' | relative_url }}#candidate-architecture) describe one outcome. The proposed services and deployment assumptions require confirmation. |
| Risks and feasibility | R1–R6 have proposed owners and checks. Review the [first estimate]({{ '/ver4.x/iterations/' | relative_url }}#project-estimate) and measure target resource use. The [platform availability assumption]({{ '/ver4.x/deployment/' | relative_url }}#failure-boundaries) settles the site outage question. |
| Concurrence | Accepted after the I3 review. The architect authorized the first Elaboration iteration with R1–R6 carried forward. |

### Feasibility review

Two historical Transformer runs provide a first estimate of numerical data volume. Each file contains 500 consecutive epoch numbers. Summed step counts agree with the stored summaries. The files include epoch seeds. Neither exercise uses the proposed pod and sidecar.

| Archived example | Moves | Elapsed | Epoch file |
| --- | --- | --- | --- |
| [Small model](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-500-small/summary.json) · five CPU threads | 95,161 | 49.22 s | [107,555 bytes](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-500-small/episodes.jsonl) |
| [Larger model](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-500-baseline/summary.json) · one CPU thread | 103,556 | 705.13 s | [108,468 bytes](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-500-baseline/episodes.jsonl) |

Tripling those file sizes gives approximately 323–325 kB of serialized epoch data for a 1,500-epoch run if average record size holds. This excludes in-memory object overhead, transaction copies, model weights, replay memory, package installation, indexes and replication. It cannot set a pod limit. Compare the [small configuration](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-500-small/config.json) with the [larger one](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-500-baseline/config.json). Training settings, exploration and thread counts vary, so the elapsed times do not isolate the cost of any single change.

For R5, first measure the same configuration and thread allocation on representative hardware with and without sidecar delivery. Separate provisioning time, moves per second, peak memory and the final commit. A team planning N sequential experiments needs the sum of those per-run durations plus recovery time. Concurrency cannot absorb a slow run.

### Project estimate

The [1,500-epoch trial]({{ '/ver4.x/tests/' | relative_url }}#observed-prefix-results) averaged about 2,570 moves per second. Ten distinct trials of the same duration would occupy the single slot for about 23 minutes 20 seconds before provisioning, persistence and retries. A duplicate avoids one such execution when its past result qualifies. This is an illustration for one workload. The earlier examples show why it cannot set the campaign deadline.

For planning, assume one engineer working serially, available platform services under D-73, reuse of the current learning loop and no replay or catalogue search. These are preliminary effort ranges in engineer-days, based on the work items below. They exclude waiting for infrastructure access, review time and Ax3l development.

| Increment | Work to estimate | Initial range |
| --- | --- | --- |
| E1 | Prove module identity, isolated checking and a runnable replacement | 4–7 |
| E2 | Demonstrate admission, ownership, one final commit, recovery and measurement | 6–10 |
| C1 | Complete catalogue, eight combinations, read contracts and diagnostics | 5–9 |
| C2 | Integrate control, telemetry, contention and regression checks | 4–7 |
| T1 | Rehearse deployment, migration, restoration and acceptance | 3–5 |
| Total | Re-estimate after each Elaboration demonstration | 22–38 |

**E2 planning update.** The [local verification]({{ '/ver4.x/tests/' | relative_url }}#local-measurements) took 183.6 seconds from sidecar launch to reading the 1,500-epoch result. Ten distinct runs at that pace would use about 30 minutes 36 seconds of serial execution. This excludes pod scheduling and image pulls. Differences in host load prevent attributing the change from I3 to the sidecar. The original ranges for C1, C2 and T1 total 12–21 engineer-days beyond Elaboration. Revisit those ranges after the target demonstration establishes the work still needed for isolation and recovery.

The largest unknowns are isolation of client code and atomic recovery across process boundaries. If either requires another service or a different execution model, re-estimate before Construction. The 300–310 MiB worker measurements omit several components. They cannot determine the pod memory limit.

### Open architecture questions

- **R6 · Runtime identity.** [The same declared experiment on a new baseline]({{ '/ver4.x/analysis/' | relative_url }}#runtime-changes) may use different resolved packages. Record the difference and test whether comparisons still hold before changing matching policy.
- **R2 · Operator boundary.** Proposed division of work after [exhausted retries]({{ '/ver4.x/deployment/' | relative_url }}#operator-recovery-scenario) gives the operator authority to request recovery and Snake Lab responsibility for checking ownership and recording the outcome. E2 uses an explicit retry operation with a trusted local operator identity. Confirm authentication for the deployment management channel before enabling it.
- **R5 · Workload.** Set an acceptable campaign duration and recovery interval against the representative experiment mix. Measure the platform resource offer and revise the initial estimate before committing to a construction schedule.

These are inputs to the LCO review. Local checks can inform the decision before the integrated tests below. The Life Cycle Architecture milestone requires observed results.

### I3 recommendation

The architect accepted the move to a focused Elaboration iteration. The [local observations]({{ '/ver4.x/tests/' | relative_url }}#observed-prefix-results) support testing the reviewed duplicate rule unchanged. Keep one reproducible runtime for an Ax3l campaign and preserve the actual environment with each result as a proposed mitigation for R6. Keep all six risks open until their integrated checks. The first Elaboration decision concerns whether a client replacement can run inside the agreed trust boundary.

## Elaboration

| Iteration | Increment | Evidence for review |
| --- | --- | --- |
| E1 · Register and run | Register one replay replacement in isolation. Compare it with an explicitly selected built-in baseline. Refuse a bad signature, conflicting requirements and a bad configuration. | T02–T03. Verify the exact versions, isolated imports, resource limits and separation of sidecar credentials. |
| E2 · Recover and read | Join asynchronous admission to a disposable attempt and one durable completion. Recover after lost replies, pod loss and service restart. | T04–T07. Verify one dataset and complete attempt history. Measure startup, throughput, memory and commit latency over 1,500 epochs. |
| E3 · Integrate BMOps Spruce | Package one offline CPU image and verify the DBA handoff. Recover the same attempt before UID binding and reconcile its result before retirement. | T03–T07. Compare the candidate with E2 and repeat the [owner procedure](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/e3.md) on assigned hardware. |

### Life Cycle Architecture

**Disposition · Open.** The architect authorized the [4.x demonstration]({{ '/ver4.x/deployment/' | relative_url }}#target-demonstration). BMOps resolved the initial access denial with a dedicated development scope. The owner verified discovery and database readiness. BMOps inspected the login. Schema migration and credential delivery to the sidecar remain open. Managed execution and recovery remain open. The 3.x service and Ax3l 5.x experiment stay outside this work.

| Question | Observed in the [private Galera cluster]({{ '/ver4.x/tests/' | relative_url }}#galera-demonstration) | Still required on the [target]({{ '/ver4.x/deployment/' | relative_url }}#target-demonstration) |
| --- | --- | --- |
| R2 · Can two writers assign two IDs? | The first concurrent trial exposed a transaction conflict. Repeating the entire admission decision once after the confirmed abort returned a single ID and one duplicate. | Confirm the routing policy and consistency guarantees of the managed endpoint. |
| R2 · Can the controller recover ownership? | A new reader recovered the attempt binding. A changed UID under the old pod name failed the identity check. The test supplied the pod metadata. | Restart the controller with a live attempt. Verify effective pod identity, health, eviction and enforcement of the retry limit. |
| R2 · Can we resolve an uncertain commit? | Reconnecting on a second member distinguished a committed result from an interrupted write. A third member confirmed all 1,500 synthetic records. | Demonstrate the same cases through the assigned endpoint and credential path. |
| R3 and R4 · Is the execution boundary acceptable? | The [sidecar rehearsal]({{ '/ver4.x/tests/' | relative_url }}#sidecar-rehearsal) separates the database account and learner. The game and client code still share a process. | Demonstrate effective pod, package, resource, network and credential boundaries. Ax3l still reviews client logic. |
| R1, R5 and R6 · Can the campaign rely on the results? | The CPU comparison and measurements cover one workstation runtime. | Compare the registered baseline and replacement on the assigned images and hardware. Review the acceptable campaign duration with Ax3l. |

The recovery activity now handles confirmed eviction, an assigned limit and a concurrent commit using supplied observations. Continue Elaboration until the live evidence is reviewed. The architecture decision covers normal service availability under D-73. It excludes a site outage.

### E3 assessment

**Local result.** The [history checks]({{ '/ver4.x/tests/' | relative_url }}#quince-control-review) preserve both originals, admit an independent control and recover a lost start without another creation. The [decision]({{ '/ver4.x/design/' | relative_url }}#independent-control-history) binds every consumer before its first write.

**Next operation.** Use the [split owner and database roles]({{ '/ver4.x/design/' | relative_url }}#owner-and-database-authority) for T07. After the coordinated [handoff](https://github.com/NadimGhaznavi/snake-lab/blob/main/deploy/e3/README.md), run [owner preflight](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/e3.md#owner-operation). The [target demonstration]({{ '/ver4.x/deployment/' | relative_url }}#target-demonstration) still requires actual placement, delivery, recovery, comparison and retirement on assigned hardware. Life Cycle Architecture remains open.

### E2 assessment

**What the local demonstration establishes.** The same durable ID survives a lost reservation reply and worker replacement. The sidecar streams measurements into memory. A historical read can return measurements only after the final transaction. The [trial results]({{ '/ver4.x/tests/' | relative_url }}#e2-results) cover two independent CPU budgets. [Recovery exercises]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures) cover a lost commit acknowledgement, an interrupted transaction, retired writers and exhaustion of automatic retries.

**What remains for Life Cycle Architecture.** R1 has evidence for one fixed baseline. R2 has local ownership and recovery evidence. Confirm pod identity and authoritative Galera reads in the target environment. R3 still needs enforced credential, resource and network isolation there. R4 still relies on reviewed client implementations. R5 needs measurements on the proposed hardware against a campaign duration. R6 requires a repeatable runtime across upgrades. The site outage exclusion under D-73 stands.

**T04–T07 decision.** Retain versioned registration, conditional ownership, the in-memory buffer and a single transaction for the next demonstration. Keep budget independence as a client responsibility under D-64. The test caught a trainer that changed loss with the requested budget even when all other fields agreed.

**Recommended next demonstration.** Keep the same workload and seed. Run the same admission, loss, replacement and commit checks on the target deployment. Compare actual image, effective packages, CPU allocation, memory limits and completion times with the local record. Require evidence of one live owner, one durable dataset and no access to service credentials from the learning container. Review the results before committing to Construction.

### After a lost commit reply

The sidecar first needs the outcome for its own simulation and attempt. This diagram assumes that the attempt still owns the right to finish or has completed. A retired writer must stop. Each terminal symbol ends one reconciliation decision.

<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "activity", "title": "E2 · After a lost commit reply", "nodes": [{"id": "start", "type": "initial"}, {"id": "read", "type": "action", "modelId": "storage", "name": "Read authoritative state"}, {"id": "outcome", "type": "decision", "name": "Outcome?"}, {"id": "committed", "type": "action", "modelId": "records", "name": "Return stored result"}, {"id": "hold", "type": "action", "modelId": "admission", "name": "Keep slot and buffer"}, {"id": "retry", "type": "action", "modelId": "sidecar", "name": "Retry same transaction"}, {"id": "lost", "type": "action", "modelId": "attempt", "name": "Apply retry limit"}, {"id": "stop", "type": "final"}], "flows": [{"id": "f1", "source": "start", "target": "read"}, {"id": "f2", "source": "read", "target": "outcome"}, {"id": "case0", "source": "outcome", "target": "committed", "guard": "committed"}, {"id": "done0", "source": "committed", "target": "stop"}, {"id": "case1", "source": "outcome", "target": "hold", "guard": "unknown"}, {"id": "done1", "source": "hold", "target": "stop"}, {"id": "case2", "source": "outcome", "target": "retry", "guard": "no commit, live buffer"}, {"id": "done2", "source": "retry", "target": "stop"}, {"id": "case3", "source": "outcome", "target": "lost", "guard": "no commit, buffer lost"}, {"id": "done3", "source": "lost", "target": "stop"}]}</script>

A transient read failure leaves the decision open. A known rollback with a live buffer allows another write without restarting training. Confirmed buffer loss and absence of a result permit a fresh attempt from epoch 1, subject to the retry limit. See [the decision table]({{ '/ver4.x/design/' | relative_url }}#reconciling-an-uncertain-outcome).

### E1 assessment

The [first demonstration]({{ '/ver4.x/tests/' | relative_url }}#e1-replay-substitution) connected UC-005, UC-001 and UC-006 through an isolated local worker and a disposable MariaDB catalogue. Changing one reference changed training. Keeping all three built-ins reproduced the unmodified simulator. Retain the three factory interfaces for E2.

R3 has local evidence for separation of credentials, packages and processes. Establish the equivalent controls in the target workload before accepting external submissions. R4 remains a client trust assumption. E1 deliberately uses one process for the game and learning code. R1 and R6 need longer paired runs in the deployment runtime.

**Handoff to E2.** Lose the acknowledgement immediately after committing a reservation. Resubmit the same configuration. Demand the original simulation ID and one owner, then disconnect the client and read the final dataset by that ID. Follow [T04 through T07]({{ '/ver4.x/tests/' | relative_url }}#inception-and-elaboration). Keep the Life Cycle Architecture milestone open until the deployment and recovery evidence is available.

### First demonstration

Start with [A and B]({{ '/ver4.x/' | relative_url }}#a-baseline-and-one-change). One client registers the replay replacement, gets its version, chooses all three versions explicitly and runs the baseline followed by the substitution. A second client can recover the exact file by role and version.

1. **Identify the source.** T02 compares equivalent Python and exact dependency pins. Repeat registration while the slot is occupied. A changed pin creates a distinct version. A syntax error retains a diagnostic without issuing a version.
2. **Verify the boundary.** T03 checks that inspection and execution cannot obtain service credentials. Record the image and resolved packages. Test a conflicting combination while preserving both individual registrations.
3. **Observe one change.** Execute smoke runs with identical seed and settings except replay version. Check that the selected implementation is actually called. Return both validator errors in the negative case. A score improvement is irrelevant to this test.

Preserve the requests, version responses, environment records, validator diagnostics and evidence of the selected calls. If isolation cannot be demonstrated, stop before running supplied code and revisit R3. Carry durable results and lost replies into E2.

The Life Cycle Architecture milestone requires an integrated demonstration on representative hardware. Review whether isolation is enforceable, whether common epochs match under different budgets, and whether sidecar memory and throughput are acceptable. Record the platform assumptions, observations and revised estimate.

## Construction

C1 integrates all eight combinations, the version catalogue and result retrieval. C2 exercises conflicting clients, control and telemetry under load. T08 and T09 verify the outcomes. The single execution slot stays in force. Review migration, support and recovery procedures before Initial Operational Capability.

## Transition

T1 rehearses delivery and restoration with BMOps. An independent client checks the restored configuration, registered source and full results. Product release requires operational evidence and acceptance. See [T10]({{ '/ver4.x/tests/' | relative_url }}).

## I1 review record

The earlier draft assumed inline Python, automatic defaults, queued work and partial historical reads. The reviewed contract replaces those assumptions with [registration]({{ '/ver4.x/uc-005/' | relative_url }}), explicit versions, immediate admission decisions and complete results. Ax3l owns experiment selection and the 1,500-epoch convention. Catalogue discovery, historical replay and detailed timing remain deferred. Freeze the standard metrics before the campaign. [Control]({{ '/ver4.x/uc-004/' | relative_url }}) details remain proposed.

## UC-002 reporting assessment

D-76 and D-77 extend the existing retrieval goal. The [cross-run checks]({{ '/ver4.x/tests/' | relative_url }}#cross-run-reporting)
show that a client can answer its own questions using the published
relations and inspect a selected episode. The experiment designer owns
the comparison. Operational recovery and managed rollout still require
their own E3 evidence. [Automatic reporting]({{ '/ver4.x/uc-002/' | relative_url }}#automatic-ingestion) now covers the
Neuromancer worker path. An offline handoff survived a restart. A fresh
MCP client recovered the entire observed episode. Managed E3 integration
and host reboot testing are separate from that result.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/iterations.md)
