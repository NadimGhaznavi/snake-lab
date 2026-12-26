---
title: "Design · Accept once and recover the result"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-design
permalink: /ver4.x/design/
description: "Snake Lab Server 4.x · Unified Process draft for review"
---
{% include ver4-nav.html %}

**Candidate for E1 and E2.** This design covers the core paths of [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}) and [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}). It proposes a durable submission record, a separate environment for learning code and a trusted game controller. Assume BMOps provides [isolated execution and durable storage]({{ '/ver4.x/deployment/' | relative_url }}#services-requested-from-bmops). The client protocol and storage implementation remain open. The names below describe responsibilities for the rewrite.

## From analysis to design

| Analysis responsibility | Proposed design owner | Interface or record |
| --- | --- | --- |
| Simulation request | Client interface and admission activity | Describe a contract, submit an experiment, recover a submission decision |
| Admit experiment | Admission activity, module catalog and isolated checking interface | Resolve each role, freeze the selection, check declarations, load and inspect signatures in isolation |
| Module selection | Experiment specification entity | Settings, seed, contract revision, runtime image digest and three role entries with origin and immutable version or source reference |
| Conduct simulation | Run activity, game rules and isolated learning interface | Claim one run, request action values, apply the selected action, supply the resulting transition, request training and record outcomes |
| Simulation run and episode | Run and episode entities, durable run store interface | Reserve, accept, claim, append an episode, finish, read a consistent view |
| Retrieve run and simulation data | Retrieval activity and client interface | Check access, return run metadata and page through the requested episodes |

The store owns atomic updates. The activities own decisions. Entities carry values without credentials or transport logic. The client interprets and ranks the results.

## Admission

<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "sequence", "title": "UC-001 · Decide a new submission", "lifelines": [{"id": "client", "modelId": "client", "name": "Client"}, {"id": "admit", "modelId": "admission", "name": "Admission"}, {"id": "store", "modelId": "storage", "name": "Run store"}, {"id": "check", "modelId": "checker", "name": "Isolated check"}], "messages": [{"id": "m1", "from": "client", "to": "admit", "label": "Submit key and experiment"}, {"id": "m2", "from": "admit", "to": "store", "label": "Reserve key and selection"}, {"id": "m3", "from": "store", "to": "admit", "label": "New reservation", "kind": "reply"}, {"id": "m4", "from": "admit", "to": "check", "label": "Load and inspect interfaces"}, {"id": "m5", "from": "check", "to": "admit", "label": "Compatible", "kind": "reply"}, {"id": "m6", "from": "admit", "to": "store", "label": "Accept and queue atomically"}, {"id": "m7", "from": "store", "to": "admit", "label": "Stored run ID", "kind": "reply"}, {"id": "m8", "from": "admit", "to": "client", "label": "Run ID and selection", "kind": "reply"}, {"id": "m9", "from": "check", "to": "admit", "label": "Signature mismatch", "kind": "reply"}, {"id": "m10", "from": "admit", "to": "store", "label": "Record refusal only"}, {"id": "m11", "from": "store", "to": "admit", "label": "Refusal stored", "kind": "reply"}, {"id": "m12", "from": "admit", "to": "client", "label": "Role and expected input", "kind": "reply"}], "fragments": [{"operator": "alt", "operands": [{"guard": "compatible", "messageIds": ["m5", "m6", "m7", "m8"]}, {"guard": "incompatible", "messageIds": ["m9", "m10", "m11", "m12"]}]}]}</script>

The diagram follows a new, well-formed request. A missing replay argument returns a specific refusal. An accepted submission becomes visible and eligible for execution together, before the client receives its run ID.

1. The client supplies a submission key within its authorized scope. Validate the request envelope without importing code. Identify the original request by settings, seed, explicit role choices, exact supplied sources, requested contract and dependencies. A previously seen key is resolved **before** consulting today's defaults.
2. For a fresh key, resolve only omitted roles. Persist the selection and immutable source references with a unique reservation. Concurrent contenders read the winner. A checker loads the exact selection, constructs the three objects and inspects their call signatures in disposable isolation. No learning methods are called.
3. On a valid response for the current reservation, record the decision, run and pending work together. Invalid interfaces produce a refusal without a run. A missing checker or expired check produces a service error. Discard its environment and ignore late replies. A bounded retry must use the original selection.
4. For the same key and same request, return checking, temporary unavailability or the saved decision. A different request under the same key conflicts. Deliberately repeating an experiment requires a new key. Retain decisions through the agreed retry window and disclose that window to clients.

**Tradeoff.** A synchronous reply is simple until container startup exceeds a client timeout. A recoverable submission key adds state but lets a client reconnect before it has a run ID. A checking acknowledgement never means the experiment was accepted. Measure startup before choosing how long a client waits.

## Executing a run

| Current state | Event and authority | Recorded outcome |
| --- | --- | --- |
| Queued | One controller claims the run with a unique attempt identity | Running with that owner. Other claims lose. |
| Running | Owner records a completed episode | Store episode and progress together, unique by run and ordinal. Repeated identical writes have no additional effect. |
| Running | Owner completes the game budget | Store final progress and completed state together. Make results readable before any notification. |
| Queued or running | Isolation fails, the owner is lost or an output violates the format | Record failure and the reason. Preserve committed episodes and reject late writes. |
| Running or paused | Optional control request | If [UC-004]({{ '/ver4.x/uc-004/' | relative_url }}) is retained, confirm pause at a safe boundary, resume with the same selection and confirm cancellation only after execution stops. |

Each transition checks current state and ownership in the store. A queued cancellation can finish without starting work. If completion commits first, cancellation reports completion. If cancellation takes ownership first, the previous owner cannot complete the run. Terminal results never change. On recovery, reconcile expired ownership before reporting failure. Replaying partial training would require a separate checkpoint contract. The first design leaves an interrupted run failed.

The trusted controller owns game state, exploration, moves, rewards and episode recording. Only bounded, typed data crosses the learning boundary. All three learning objects live together in the isolated environment so a replacement trainer can reference the actual model and replay objects. The controller sends observations and transitions and receives action values and optional loss. It never accepts a client-computed score, executable object or database instruction. Use the [proposed module formats]({{ '/ver4.x/uc-001/' | relative_url }}) as the starting point.

During actual use the adapter checks the formats of calls it mediates. A custom trainer may do arbitrary internal work. The server cannot certify calls made privately between supplied objects. It checks observable exchanges only. A constant model output of the right shape is valid. A two-value reply for three actions fails that run with role, operation, expected and observed format.

## Reading and observing

A read returns state, selection, contract and the highest committed episode number together. Page by run ID and episode number up to that number to avoid mixing two points in time. Distinguish an empty active run, a completed zero score, failure and inaccessible data. Restrict raw source access separately. A live feed for [UC-003]({{ '/ver4.x/uc-003/' | relative_url }}), if retained, may drop updates. The durable record remains authoritative.

## Decisions to test

- **Isolation versus throughput.** One process for game and submitted modules reduces calls but lets the experiment alter official observations. Prefer a separate game authority. Measure the cost per move, including serialization and startup, before choosing placement.
- **Shared data versus process memory.** Process-local run status is simple but loses a decision when a replica disappears. Test durable, conditional writes under concurrent claims. MariaDB is an existing candidate. Choose storage after the recovery and throughput checks.
- **Transport.** Compare the existing ZeroMQ client contract with a bounded request interface supported by the available BMOps audience and routing policy. Determine source size, result paging, authentication and legacy client needs before selecting either. The approval of one transport does not imply support for a separate streaming path.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/design.md)
