---
title: "Iteration plan · From review to evidence"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-iterations
permalink: /ver4.x/iterations/
description: "Snake Lab Server 4.x · Unified Process Inception review"
---
{% include ver4-nav.html %}

**Inception I3 · Feasibility review.** I1 established [75 decisions]({{ '/ver4.x/decisions/' | relative_url }}). I2 traced them through the models. I3 tests the assumptions behind matching and measurement with [local experiments]({{ '/ver4.x/tests/' | relative_url }}#local-prefix-experiment). The Life Cycle Objectives milestone is open. The 4.x deployment remains proposed.

## Inception

### Why build this service

Ax3l needs to vary one learning algorithm without maintaining a separate Snake Lab fork for each experiment. Today a client can change configured settings. The proposed catalogue extends that ability to learning code. The payoff is a reproducible record of what ran and reuse of already completed work. The principal costs are isolated Python environments, dependency setup, permanent storage and recovery of interrupted work.

Success for the researcher means being able to change only replay memory, recover the precise versions and measurements of both runs from a new connection, and distinguish a failed implementation from an unsuccessful learning strategy. The [worked example]({{ '/ver4.x/' | relative_url }}#a-baseline-and-one-change) and [paper review]({{ '/ver4.x/tests/' | relative_url }}#t01-paper-review) specify that outcome. Financial return, projected throughput and delivery dates have not been estimated.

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
| R1 · Critical · A longer run can give different early measurements | A duplicate can silently answer the wrong experiment. | Ax3l and Snake Lab, T07. Compare independent runs with identical seeds and pinned environments. | Quarantine the comparison and review D-16, D-25 and D-64 before reuse. |
| R2 · Critical · Uncertain ownership after failure | Two writers or two running workers can corrupt the outcome. | Snake Lab and BMOps, [T06]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures). Lose the commit reply and present a stale writer. | Hold the slot until ownership and commit outcome are established. |
| R3 · Critical · Dependency execution escapes intended isolation | Supplied code could reach infrastructure or unrelated data. | BMOps, T03. Demonstrate checks and execution without service credentials, uncontrolled access or inherited state. | Block supplied execution when the required boundary is unavailable. |
| R4 · Significant · Learning code can change the game inside its process | Measurements can misrepresent the experiment. | Ax3l reviews submitted code. Snake Lab documents the trust assumption under D-48. | Exclude unreviewed code from the campaign and reassess process separation if independent scoring is needed. |
| R5 · Significant · Buffer or commit exceeds available capacity | Lost work, long slot occupancy or repeated failure. | Snake Lab, T07. Measure sidecar peak memory, startup and final transaction costs against the baseline. | Revise resource allocation or the design before accepting the workload. |
| R6 · Significant · A runtime change alters the same declared experiment | Historical results might no longer be comparable. | Catalogue and runtime owners, T02 and T08. Compare recorded transitive versions and runtime identities across revisions. | Bring cross-runtime matching back to review. No new identity dimension has been approved. |

### Life Cycle Objectives

| Criterion | Current assessment |
| --- | --- |
| Scope and value | The client boundary, desired experiment and explicit deferrals are documented. Operator recovery needs an agreed entry point. |
| Key requirements | [T01]({{ '/ver4.x/tests/' | relative_url }}#executable-admission-examples) exercises eight selections and the threshold cases in a local decision model. Supplementary requirements still need workload targets. |
| Candidate architecture | Five [architectural views]({{ '/ver4.x/' | relative_url }}#candidate-architecture) describe one outcome. The proposed services and deployment assumptions require confirmation. |
| Risks and feasibility | R1–R6 have proposed owners and checks. Obtain a resource envelope and an effort estimate. The [platform availability assumption]({{ '/ver4.x/deployment/' | relative_url }}#failure-boundaries) settles the site outage question. |
| Concurrence | Ask the architect to assess the objectives and remaining exposure after the evidence review. No milestone approval is inferred from the decision count. |

### Feasibility review

Two historical Transformer runs provide a first estimate of numerical data volume. Each file contains 500 consecutive epoch numbers. Summed step counts agree with the stored summaries. The files include epoch seeds. Neither exercise uses the proposed pod and sidecar.

| Archived example | Moves | Elapsed | Epoch file |
| --- | --- | --- | --- |
| [Small model](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-500-small/summary.json) · five CPU threads | 95,161 | 49.22 s | [107,555 bytes](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-500-small/episodes.jsonl) |
| [Larger model](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-500-baseline/summary.json) · one CPU thread | 103,556 | 705.13 s | [108,468 bytes](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-500-baseline/episodes.jsonl) |

Tripling those file sizes gives approximately 323–325 kB of serialized epoch data for a 1,500-epoch run if average record size holds. This excludes in-memory object overhead, transaction copies, model weights, replay memory, package installation, indexes and replication. It cannot set a pod limit. Compare the [small configuration](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-500-small/config.json) with the [larger one](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-500-baseline/config.json). Training settings, exploration and thread counts vary, so the elapsed times do not isolate the cost of any single change.

For R5, first measure the same configuration and thread allocation on representative hardware with and without sidecar delivery. Separate provisioning time, moves per second, peak memory and the final commit. A team planning N sequential experiments needs the sum of those per-run durations plus recovery time. Concurrency cannot absorb a slow run.

### Open architecture questions

- **R6 · Runtime identity.** [The same declared experiment on a new baseline]({{ '/ver4.x/analysis/' | relative_url }}#runtime-changes) may use different resolved packages. Record the difference and test whether comparisons still hold before changing matching policy.
- **R2 · Operator boundary.** Exhausting execution retries requires [operator intervention]({{ '/ver4.x/deployment/' | relative_url }}#operator-recovery-scenario). Confirm which service owns the operator interaction and which evidence allows new admission.
- **R5 · Workload.** Set an acceptable campaign duration and recovery interval against the representative experiment mix. Establish the platform resource offer and an effort estimate before committing to a construction schedule.

These are inputs to the LCO review. Local checks can inform the decision before the integrated tests below. The Life Cycle Architecture milestone requires observed results.

## Elaboration

| Iteration | Increment | Evidence for review |
| --- | --- | --- |
| E1 · Register and run | Register one replay replacement in isolation. Compare it with an explicitly selected built-in baseline. Refuse a bad signature, conflicting requirements and a bad configuration. | T02–T03. Verify the exact versions, isolated imports, resource limits and separation of sidecar credentials. |
| E2 · Recover and read | Join asynchronous admission to a disposable attempt and one durable completion. Recover after lost replies, pod loss and service restart. | T04–T07. Verify one dataset and complete attempt history. Measure startup, throughput, memory and commit latency over 1,500 epochs. |

The Life Cycle Architecture milestone requires an integrated demonstration on representative hardware. Review whether isolation is enforceable, whether common epochs match under different budgets, and whether sidecar memory and throughput are acceptable. Record the platform assumptions, observations and revised estimate.

## Construction

C1 integrates all eight combinations, the version catalogue and result retrieval. C2 exercises conflicting clients, control and telemetry under load. T08 and T09 verify the outcomes. The single execution slot stays in force. Review migration, support and recovery procedures before Initial Operational Capability.

## Transition

T1 rehearses delivery and restoration with BMOps. An independent client checks the restored configuration, registered source and full results. Product release requires operational evidence and acceptance. See [T10]({{ '/ver4.x/tests/' | relative_url }}).

## I1 review record

The earlier draft assumed inline Python, automatic defaults, queued work and partial historical reads. The reviewed contract replaces those assumptions with [registration]({{ '/ver4.x/uc-005/' | relative_url }}), explicit versions, immediate admission decisions and complete results. Ax3l owns experiment selection and the 1,500-epoch convention. Catalogue discovery, historical replay and detailed timing remain deferred. Freeze the standard metrics before the campaign. [Control]({{ '/ver4.x/uc-004/' | relative_url }}) details remain proposed.

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/iterations.md)
