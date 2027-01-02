---
title: "Design · Admission and recovery"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-design
permalink: /ver4.x/design/
description: "Snake Lab Server 4.x · Unified Process Elaboration E2"
---
{% include ver4-nav.html %}

The service resolves identity before spending a simulation slot. MariaDB records the reservation before the client receives a new ID. The pod can then start asynchronously. [Analysis]({{ '/ver4.x/analysis/' | relative_url }}) explains why a simulation and an attempt have different lifetimes.

## Admission


<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "sequence", "title": "UC-001 · Match before reserving a slot", "lifelines": [{"id": "client", "modelId": "client", "name": "Client"}, {"id": "admission", "modelId": "admission", "name": "Admission"}, {"id": "storage", "modelId": "storage", "name": "MariaDB"}, {"id": "service", "modelId": "service", "name": "K3s"}], "messages": [{"id": "m1", "from": "client", "to": "admission", "label": "Complete configuration", "kind": "call"}, {"id": "m2", "from": "admission", "to": "storage", "label": "Resolve versions and match", "kind": "call"}, {"id": "m3", "from": "storage", "to": "admission", "label": "Prior outcome or slot state", "kind": "reply"}, {"id": "m4", "from": "admission", "to": "client", "label": "Existing ID or diagnostics", "kind": "reply"}, {"id": "m5", "from": "admission", "to": "client", "label": "BUSY", "kind": "reply"}, {"id": "m6", "from": "admission", "to": "storage", "label": "Reserve slot and save run", "kind": "call"}, {"id": "m7", "from": "storage", "to": "admission", "label": "Committed ID", "kind": "reply"}, {"id": "m8", "from": "admission", "to": "client", "label": "New ID", "kind": "reply"}, {"id": "m9", "from": "admission", "to": "service", "label": "Provision attempt", "kind": "signal"}], "fragments": [{"operator": "alt", "operands": [{"guard": "match", "messageIds": ["m4"]}, {"guard": "busy, no match", "messageIds": ["m5"]}, {"guard": "free, no match", "messageIds": ["m6", "m7", "m8", "m9"]}]}]}</script>

Validate the request before comparison. Treat the match and slot reservation as one concurrency decision. A losing contender rechecks the winner before replying. An identical request recovers the active run, even after the first reply was lost. Other work receives `BUSY`. No waiting queue or client-generated submission key is needed. [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}#duplicate-detection) defines the comparison order.

### Matching a snapshot

The [I3 decision model]({{ '/ver4.x/implementation/' | relative_url }}#the-admission-prototype) separates three facts. The comparison uses a snapshot of all settings except the top-level epoch budget. A stored result or active run supplies its **configured budget**. A known client execution error supplies the **observed failure epoch**. Validation rejection requires an exact budget. A nested module option named `epochs` remains an ordinary setting.

Use the longest eligible completion first. Then check exact rejection, known client failure and the active owner, in that order. If no match exists, check the halt and slot state before proposing reservation. Only the transaction below can turn that proposal into an acknowledged ID. See [the overlapping cases]({{ '/ver4.x/uc-001/' | relative_url }}#completed-and-active-matches).

## Interfaces and ordering

The following operations are design responsibilities. Their wire formats are open. Each connects a [collaboration]({{ '/ver4.x/analysis/' | relative_url }}#responsibilities-shared-by-the-use-cases) to a point at which its answer becomes reliable.

| Operation | Inputs and owner | When the caller may rely on the reply |
| --- | --- | --- |
| Register | The catalogue takes the role, source and pins. | After validation and a final uniqueness check agree on one registered pair. A concurrent winner supplies the duplicate response. |
| Match or reserve | Admission takes the complete configuration. | Return a match against one consistent view, or acknowledge a new ID only after a durable reservation. Recheck ownership if state changed during matching. |
| Claim an attempt | Execution management takes the simulation ID and previous owner, if any. | Start a replacement only after confirming loss and invalidating the previous owner's right to complete. |
| Finish | The sidecar supplies the owning attempt and complete measurements. | A conditional transaction checks ownership, the right to complete and the exact epoch set. It commits the result and successful attempt together. |
| Read | Retrieval takes an ID and optional bounds. | Report state and data from a consistent read of that simulation. A lost event cannot change the answer. |

## Selecting the learning code

In [E1]({{ '/ver4.x/tests/' | relative_url }}#e1-replay-substitution), the host validates the complete standard settings and resolves the three version references. Two exact pins for the same distribution must agree. An incompatible combination fails before launching the simulation. A new request can still use each valid module independently.

The worker provisions the combined pins, loads the selected sources and passes deeply read-only settings to all three validators. If they return messages, the client sees the role and version for each message. A validator exception is an implementation error. Only a successful validation reaches the factories. Build the model and replay first, then pass both to the trainer. The game appends one transition per move. The trainer asks for a batch at the end of each game.

The E1 driver keeps a single slot and exact rejections in process memory to test the [factory boundary]({{ '/ver4.x/implementation/' | relative_url }}#e1-component-interfaces). [E2]({{ '/ver4.x/implementation/' | relative_url }}#e2-execution-path) moves the reservation, attempt identity, diagnostics and completion into MariaDB.

## Owner and database authority

The owner needs to complete one attempt without exposing a wider Kerberos grant to a database process. Keep [BMOps calls](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/interface/Pine.py) on Sally. A dedicated [SSH transport](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/interface/Runner.py) carries the operation and approved identity to Wintermute. The [receiver](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/runner.py) chooses its own private delivery. No host, database, SQL, worker token or executable comes from the request. A shared ticket would expand both roles. A separate manual exchange would leave recovery dependent on copied receipts.

Only a confirmed claim can lead to start. After a lost reply the owner reads the simulation and observes its saved key. The runner checks the number and UID before reconciling. An uncertain commit blocks retirement. A replacement requires the previous UID retired and the expected attempt number inside the claim transaction. See the [failure observations]({{ '/ver4.x/tests/' | relative_url }}#owner-isolation).

## Executing a run

| Phase | State owner and evidence |
| --- | --- |
| Provisioning | Record the simulation and attempt before binding a disposable pod. Reconcile the attempt identity if provisioning loses its reply. |
| Installing dependencies | Combine the baseline with exact pins. Diagnose conflicts by role and preserve the resolved environment. |
| Validating | Run every validator against the same read-only settings. Preserve consolidated rejections separately. |
| Running | Game, model, memory and trainer share one process. The sidecar buffers measurements. No MariaDB writes in the hot loop. |
| Persisting | The sidecar verifies the complete epoch set and [commits once]({{ '/ver4.x/uc-002/' | relative_url }}#when-the-data-becomes-visible). The slot stays occupied. |
| Completed | Publish a best-effort event after commit. Release the slot and dispose of the pod. |

## Recovery

| Condition | Response |
| --- | --- |
| Server restarted | Read execution state and check for a committed result. Reconnect to a matching healthy pod without consuming a retry. Confirm loss before replacement. |
| Worker lost or infrastructure eviction | Discard the old buffer. Start a fresh attempt at epoch 1 with the original versions, configuration and seed. No checkpointing. |
| Python error, invalid output or assigned resource limit exceeded | Stop the simulation. Report the offending role and operation with observed and expected values where applicable. No automatic infrastructure retry. |
| Execution retries exhausted | Halt all execution for operator intervention. A wait for capacity consumes no retry. The retry limit is server configuration. |
| Galera write or acknowledgement lost | Keep the sidecar alive. Confirm the outcome against authoritative storage before retrying. Retrying persistence consumes no execution attempt. Never publish a second result. |

## Reconciling an uncertain outcome

The [E2 activity diagram]({{ '/ver4.x/iterations/' | relative_url }}#after-a-lost-commit-reply) and [tests]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures) exercise the following procedure for D-72–D-75. After a lost commit reply, the immediate question is whether the result already exists. A broken connection cannot answer it.

| Authoritative observation | Next action | What stays forbidden |
| --- | --- | --- |
| S completed under this attempt | Return the committed result and retire the pod. | Replaying the transaction as a new simulation. |
| Another attempt owns S, or cancellation won | Reject this writer. Follow the [control outcome]({{ '/ver4.x/uc-004/' | relative_url }}#cancellation-during-the-final-write). | Accepting late data or clearing the current owner's slot. |
| The previous transaction definitely did not commit and the current owner still holds the complete buffer | Retry the final transaction under the same attempt. | Counting a persistence retry as an execution retry. |
| No commit, confirmed loss of the only complete buffer | Retire the attempt. Apply the infrastructure retry limit and restart from epoch 1 if allowed. | Publishing surviving fragments or blending attempts. |
| The result or owner cannot yet be established | Hold the slot and preserve the live buffer until an authoritative read resolves the outcome. | Assuming a stale or unavailable read proves absence. |

A lost reply leaves the transaction outcome uncertain. The simulation remains pending until the outcome is known. See [deployment assumptions]({{ '/ver4.x/deployment/' | relative_url }}#failure-boundaries) and [T06]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures).

## Admission across database members

A row lock on one writer did not serialize a second writer on another member in the [Galera experiment]({{ '/ver4.x/tests/' | relative_url }}#galera-demonstration). For a confirmed transaction abort with MariaDB error 1213, repeat lookup, comparison and reservation together in a fresh transaction. Limit that retry to one. A second conflict, an unknown commit result or a refusal propagates to the caller. A lost reply is resolved by resubmitting the original request under the [duplicate rules]({{ '/ver4.x/uc-001/' | relative_url }}). This does not consume an execution attempt.

## Independent control history

**T07.** The owner needs an independent repeat without losing the original results. On 27 December 2026 the architect selected two DBA-owned catalogues on one Galera cluster. A new pod in the original catalogue returns a duplicate. Changing the seed changes the experiment. A second cluster adds an uncontrolled hardware difference.

The [owner](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/owner.py) echoes a fresh approval revision from the authorized offer. History stays outside the request configuration. A start check alone comes too late. [Registration](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/interface/CatalogueDb.py) and [reservation](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/interface/ExecutionDb.py) already write. Each consumer [checks the actual session](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/interface/PodDb.py) and updates the same approval row within its write transaction so closure conflicts across members.

The [controller](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/activity/Controller.py) observes the original simulation and attempt after a lost start. Binding or UID uncertainty holds the switch. During drain a definitive absent intent can release an unbound claim. The [DBA handoff](https://github.com/NadimGhaznavi/snake-lab/blob/main/deploy/e3/README.md#close-before-switching) closes the old revision and withdraws its writers before the next approval. BMOps allows one outstanding attempt across both histories. Returning to primary changes the revision and retains duplicate reuse. See [local evidence]({{ '/ver4.x/tests/' | relative_url }}#quince-control-review).

## Ownership and history

In the [local schema](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/execution.sql), `e2_slot` stores the reserved simulation and its current owner. The run retains its configuration and attempt number. A separate row per attempt records the simulation ID, attempt number, owner token, start and end times, state, failure category and diagnostics. Conditional completion prevents a retired attempt from writing after its replacement. Preserve all attempts, including unsuccessful ones. The only experimental rows come from the successful attempt.

The controller records the provider's namespace and immutable UID in a separate binding for the attempt. A repeated identical binding is idempotent. Reject an attempt to repoint the binding or reuse the UID for another attempt. A restarted controller reads the binding without claiming work. Identity alone establishes neither health nor loss. The [recovery activity](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/activity/PodRecovery.py) accepts observations from a trusted adapter. A timeout, missing observation, different UID or unknown state leaves the decision pending. Preserve a healthy attempt or a draining sidecar. Confirmed eviction consumes the infrastructure retry allowance. A confirmed violation of an assigned limit ends the run. Recheck ownership before changing durable state so that a completion committed during observation wins. The [controller](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/activity/Controller.py) observes the original key when the owner has claimed an attempt but has no UID. The database binding survives slot release. Even after a terminal pod observation the controller reads the durable outcome. A successful exit with a missing result requires investigation. Repeat UID-conditional retirement when its reply is lost. Wait for retired before claiming a replacement. The [deployment check]({{ '/ver4.x/deployment/' | relative_url }}#target-demonstration) requires both database and provider evidence.

Three execution retries is a working default for review. Resource budgets need operational measurements. See [implementation responsibilities]({{ '/ver4.x/implementation/' | relative_url }}), [deployment]({{ '/ver4.x/deployment/' | relative_url }}) and [T04–T07]({{ '/ver4.x/tests/' | relative_url }}).

## Simulation reporting

[UC-002]({{ '/ver4.x/uc-002/' | relative_url }}#search-simulation-history) has a separate read path.
Snake Lab indexes a complete successful report under its simulation ID in
one transaction after execution. The reporting database can be rebuilt
from retained evidence. A failed import leaves the authoritative result
intact. A conflicting ID cannot replace previously accepted evidence.

The reader has SELECT access to the published reporting dataset only.
The MCP process uses a separate account from import and execution. Each
client installation sees only its authorized dataset. The public contract
describes simulation facts and their meaning. Private catalogue and
operation tables stay behind the server boundary. Container placement
does not change ownership. See [deployment]({{ '/ver4.x/deployment/' | relative_url }}#reporting-processes).


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/design.md)
